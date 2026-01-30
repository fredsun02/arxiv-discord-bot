# arxiv-discord-bot

Automatically fetch new papers from arXiv, generate Chinese summaries via LLM, and push **daily digests** to Discord.

## How It Works

```
Scheduler (every N hours)
    │
    ▼
┌──────────┐     ┌───────────┐     ┌────────────┐     ┌─────────────┐
│  Fetcher  │────▶│   State   │────▶│ Summarizer │────▶│   Discord   │
│  (arXiv)  │     │ (dedup)   │     │   (LLM)    │     │(Digest Msg) │
└──────────┘     └───────────┘     └────────────┘     └─────────────┘
```

1. **Fetch** — Query arXiv API by configurable keywords (LLM, AI Agent, RAG, etc.)
2. **Dedup** — Compare against local state file; only new paper IDs pass through
3. **Summarize** — For each topic, send the top N paper abstracts to an OpenAI-compatible LLM for ~200-char Chinese summaries. Falls back to raw abstract on failure.
4. **Digest** — Group new papers by topic. Each topic produces **one** Discord message: top N papers with LLM summaries + remaining papers as title/link list.

First run records all existing papers as baseline without sending notifications.

## Digest Mode

Instead of flooding the channel with one message per paper, the bot sends **one digest per topic**:

```
┌─────────────────────────────────────────────┐
│  LLM - 8 new papers                         │
│─────────────────────────────────────────────│
│  Paper Title 1 (linked to arXiv)            │
│  Author et al.                              │
│  [LLM-generated Chinese summary]            │
│                                             │
│  Paper Title 2 ...                          │
│  Paper Title 3 ...                          │
│  ───                                        │
│  Paper Title 4 (link only)                  │
│  Paper Title 5 (link only)                  │
│  ...                                        │
│                          arxiv-discord-bot  │
└─────────────────────────────────────────────┘
```

With 4 topics, you get at most **4 messages per cycle** regardless of paper volume.

## Quick Start

```bash
git clone https://github.com/fredsun02/arxiv-discord-bot.git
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
  LLM:
    filters:
      - Large Language Model
      - Chain-of-Thought
      - RLHF
  AI Agent:
    filters:
      - AI Agent
      - Tool Use
      - Multi-Agent
  # Add your own topics here...

max_results: 10                # Papers per topic per fetch
digest_top_n: 3                # Papers per topic with LLM summaries (rest are title+link only)
schedule_interval_hours: 6     # Polling interval
state_file: data/seen_papers.json
```

Add or remove topics by editing the `keywords` section. Each topic can have multiple filter strings, joined with OR in the arXiv query.

## Project Structure

```
├── main.py          # Entry point: scheduler, signal handling, digest pipeline
├── fetcher.py       # arXiv paper fetching via arxiv library
├── state.py         # Seen-paper tracking with atomic JSON writes
├── summarizer.py    # LLM summarization with one-shot prompting and output cleaning
├── notifier.py      # Discord digest embed building and webhook posting
├── config.yaml      # Keywords and schedule configuration
├── .env.example     # Environment variable template
└── data/
    └── seen_papers.json  # Runtime state (auto-created)
```

## Features

- **Digest mode** — One message per topic instead of per paper; no channel flooding
- **Keyword-configurable** — Track any arXiv topic by editing `config.yaml`
- **LLM summaries** — Chinese summaries via any OpenAI-compatible API; one-shot prompting with output cleaning; auto-fallback to raw abstract on failure
- **Deduplication** — Only notifies on genuinely new papers; cross-topic dedup included
- **Rate-limit aware** — Respects Discord's 30 req/min limit with automatic retry-after handling
- **Atomic state** — Write-to-temp-then-rename prevents state corruption on crash
- **Graceful shutdown** — Handles SIGINT/SIGTERM cleanly
- **Zero external dependencies** — Pure JSON file state, no database needed

## Deployment

```bash
# nohup
nohup python main.py &

# or with screen/tmux
screen -S arxiv-bot
python main.py
```

## Inspired By

[cv-arxiv-daily](https://github.com/Vincentqyw/cv-arxiv-daily) — Automated daily arXiv paper aggregation for Computer Vision.

## License

MIT
