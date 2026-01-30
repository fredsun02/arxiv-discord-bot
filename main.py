import logging
import os
import signal
import threading
import time

import yaml
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from dotenv import load_dotenv

from fetcher import fetch_papers
from notifier import build_digest_embed, send_to_discord
from state import filter_new_papers, load_state, save_state
from summarizer import summarize_paper

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

_shutdown = threading.Event()


def _run(config, base_url, api_key, model, webhook_url):
    keywords = config.get("keywords", {})
    max_results = int(config.get("max_results", 10))
    digest_top_n = int(config.get("digest_top_n", 3))
    state_path = config.get("state_file", "data/seen_papers.json")

    state = load_state(state_path)
    papers = fetch_papers(keywords, max_results)
    if not papers:
        log.info("No papers fetched")
        return

    if not state:
        log.info("Baseline run: recording %d papers without notification", len(papers))
        save_state(state_path, {p["paper_id"]: p["updated"] for p in papers})
        return

    new_papers = filter_new_papers(papers, state)
    if not new_papers:
        log.info("No new papers")
        return

    # Group by topic
    by_topic = {}
    for p in new_papers:
        by_topic.setdefault(p["topic"], []).append(p)

    log.info("Found %d new papers across %d topics", len(new_papers), len(by_topic))

    embeds = []
    for topic, topic_papers in by_topic.items():
        # Summarize only top N
        top = topic_papers[:digest_top_n]
        rest = topic_papers[digest_top_n:]

        summarized = []
        for p in top:
            summary = summarize_paper(p["title"], p["abstract"], base_url, api_key, model)
            summarized.append((p, summary))
            log.info("Summarized [%s] %s", topic, p["paper_id"])

        embeds.append(build_digest_embed(topic, summarized, rest))

    send_to_discord(webhook_url, embeds)

    for p in new_papers:
        state[p["paper_id"]] = p["updated"]
    save_state(state_path, state)
    log.info("Posted digests for %d topics (%d papers total)", len(by_topic), len(new_papers))


def main():
    load_dotenv()

    with open("config.yaml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    if not isinstance(config, dict):
        log.error("Invalid config.yaml: expected a mapping")
        return

    webhook_url = os.getenv("DISCORD_WEBHOOK_URL", "")
    api_key = os.getenv("LLM_API_KEY", "")
    base_url = os.getenv("LLM_API_BASE_URL", "")
    model = os.getenv("LLM_MODEL", "gpt-5.1")

    if not webhook_url or not api_key or not base_url:
        log.error("DISCORD_WEBHOOK_URL, LLM_API_KEY, and LLM_API_BASE_URL must be set in .env")
        return

    interval = int(config.get("schedule_interval_hours", 6))

    scheduler = BackgroundScheduler()
    scheduler.add_job(
        _run, IntervalTrigger(hours=interval),
        args=[config, base_url, api_key, model, webhook_url],
        max_instances=1, coalesce=True,
    )

    def _stop(signum, _frame):
        log.info("Received signal %s, shutting down...", signum)
        scheduler.shutdown(wait=False)
        _shutdown.set()

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    scheduler.start()
    log.info("Scheduler started (interval=%dh). Running initial pipeline...", interval)
    try:
        _run(config, base_url, api_key, model, webhook_url)
    except Exception:
        log.exception("Initial pipeline run failed")

    while not _shutdown.is_set():
        time.sleep(1)


if __name__ == "__main__":
    main()
