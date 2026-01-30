import json
import logging
import os
import tempfile


def load_state(filepath):
    if not os.path.exists(filepath):
        return {}
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError) as e:
        logging.warning("Failed to load state from %s: %s. Treating as empty.", filepath, e)
        return {}


def save_state(filepath, state_dict):
    directory = os.path.dirname(filepath)
    if directory:
        os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix=".tmp", dir=directory or ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state_dict, f, ensure_ascii=False, indent=2)
        os.replace(tmp, filepath)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def filter_new_papers(papers, state):
    seen = set(state.keys())
    batch = set()
    new = []
    for p in papers:
        pid = p.get("paper_id")
        if not pid or pid in seen or pid in batch:
            continue
        batch.add(pid)
        new.append(p)
    return new
