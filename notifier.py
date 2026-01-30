import logging
import time

import requests

TOPIC_COLORS = {
    "LLM": 0x3498DB,
    "AI Agent": 0xE74C3C,
    "RAG": 0x2ECC71,
    "AGI": 0x9B59B6,
}


def build_digest_embed(topic, papers_with_summaries, rest_papers):
    """Build a single digest embed for one topic.

    papers_with_summaries: list of (paper_dict, summary_str) for top N
    rest_papers: list of paper_dict without summaries
    """
    total = len(papers_with_summaries) + len(rest_papers)
    color = TOPIC_COLORS.get(topic, 0x95A5A6)

    # Build description: top N with summaries, rest as title+link list
    parts = []
    for paper, summary in papers_with_summaries:
        title = paper.get("title", "")[:100]
        url = paper.get("url", "")
        author = paper.get("first_author", "")
        parts.append(f"**[{title}]({url})**\n{author} et al.\n{summary}")

    if rest_papers:
        parts.append("---")
        for paper in rest_papers:
            title = paper.get("title", "")[:80]
            url = paper.get("url", "")
            parts.append(f"[{title}]({url})")

    description = "\n\n".join(parts)
    # Discord embed description limit is 4096
    if len(description) > 4096:
        description = description[:4093] + "..."

    return {
        "title": f"{topic} - {total} new papers",
        "description": description,
        "color": color,
        "footer": {"text": "arxiv-discord-bot"},
    }


def send_to_discord(webhook_url, embeds):
    for embed in embeds:
        payload = {"embeds": [embed]}
        while True:
            try:
                r = requests.post(webhook_url, json=payload, timeout=15)
            except requests.RequestException:
                logging.exception("Discord webhook request failed")
                break

            if r.status_code == 429:
                retry_after = 2
                try:
                    retry_after = float(r.json().get("retry_after", 2))
                except (ValueError, KeyError):
                    pass
                logging.warning("Rate limited, retrying in %.1fs", retry_after)
                time.sleep(retry_after)
                continue

            if not (200 <= r.status_code < 300):
                logging.error("Discord error %d: %s", r.status_code, r.text[:200])
            break

        time.sleep(2)
