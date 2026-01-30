# arxiv-discord-bot

Automatically fetch new papers from arXiv, generate Chinese summaries via LLM, and push them to Discord.

## How It Works

```
Scheduler (every N hours)
    │
    ▼
┌──────────┐     ┌───────────┐     ┌────────────┐     ┌─────────┐
│  Fetcher  │────▶│   State   │────▶│ Summarizer │────▶│ Discord │
│  (arXiv)  │     │ (dedup)   │     │   (LLM)    │     │(Webhook)│
└──────────┘     └───────────┘     └────────────┘     └─────────┘
```

1. **Fetch** — Query arXiv API by configurable keywords (SLAM, NeRF, SFM, etc.)
2. **Dedup** — Compare against local state file; only new paper IDs pass through
3. **Summarize** — Send each abstract to an OpenAI-compatible LLM; get a ~200-char Chinese summary. Falls back to raw abstract on failure.
4. **Notify** — Post Discord Embeds via Webhook with title, summary, authors, date, topic, and arXiv link

First run records all existing papers as baseline without sending notifications.

## Quick Start

```bash
git clone https://github.com/yourname/arxiv-discord-bot.git
cd arxiv-discord-bot
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your keys
python main.py
```

## Configuration

### Environment Variables (`.env`)

| Variable | Description |
|---|---|
| `DISCORD_WEBHOOK_URL` | Discord channel Webhook URL ([how to create](https://support.discord.com/hc/en-us/articles/228383668)) |
| `LLM_API_BASE_URL` | OpenAI-compatible API base URL (e.g. `https://api.openai.com/v1`) |
| `LLM_API_KEY` | API key for the LLM provider |
| `LLM_MODEL` | Model name (e.g. `gpt-4o-mini`, `gpt-4o`) |

### Keywords & Schedule (`config.yaml`)

```yaml
keywords:
  SLAM:
    filters:
      - SLAM
      - Visual Odometry
  NeRF:
    filters:
      - NeRF
  # Add your own topics here...

max_results: 10                # Papers per topic per fetch
schedule_interval_hours: 6     # Polling interval
state_file: data/seen_papers.json
```

Add or remove topics by editing the `keywords` section. Each topic can have multiple filter strings, joined with OR in the arXiv query.

## Project Structure

```
├── main.py          # Entry point: scheduler, signal handling, pipeline orchestration
├── fetcher.py       # arXiv paper fetching via arxiv library
├── state.py         # Seen-paper tracking with atomic JSON writes
├── summarizer.py    # LLM summarization (OpenAI-compatible API)
├── notifier.py      # Discord Webhook posting with rate-limit handling
├── config.yaml      # Keywords and schedule configuration
├── .env.example     # Environment variable template
└── data/
    └── seen_papers.json  # Runtime state (auto-created)
```

## Features

- **Keyword-configurable** — Track any arXiv topic by editing `config.yaml`
- **LLM summaries** — Chinese summaries via any OpenAI-compatible API; auto-fallback to raw abstract on failure
- **Deduplication** — Only notifies on genuinely new papers; cross-topic dedup included
- **Rate-limit aware** — Respects Discord's 30 req/min limit with automatic retry-after handling
- **Atomic state** — Write-to-temp-then-rename prevents state corruption on crash
- **Graceful shutdown** — Handles SIGINT/SIGTERM cleanly
- **Zero dependencies on external DB** — Pure JSON file state, no database needed

## Deployment

Run as a background service:

```bash
# systemd
nohup python main.py &

# or with screen/tmux
screen -S arxiv-bot
python main.py
```

## Inspired By

[cv-arxiv-daily](https://github.com/Vincentqyw/cv-arxiv-daily) — Automated daily arXiv paper aggregation for Computer Vision.

## License

MIT
