import logging
import time

import requests

TOPIC_COLORS = {
    "SLAM": 0x3498DB,
    "SFM": 0xE74C3C,
    "Visual Localization": 0x2ECC71,
    "Keypoint Detection": 0x9B59B6,
    "Image Matching": 0xF39C12,
    "NeRF": 0x1ABC9C,
}


def build_embed(paper, summary):
    topic = paper.get("topic", "")
    title = paper.get("title", "")[:256]
    return {
        "title": title,
        "url": paper.get("url", ""),
        "description": (summary or "")[:4096],
        "fields": [
            {"name": "Authors", "value": (paper.get("authors") or "N/A")[:1024], "inline": False},
            {"name": "Updated", "value": paper.get("updated") or "N/A", "inline": True},
            {"name": "Topic", "value": topic or "N/A", "inline": True},
        ],
        "color": TOPIC_COLORS.get(topic, 0x95A5A6),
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
