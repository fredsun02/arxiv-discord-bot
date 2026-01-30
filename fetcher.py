import logging

import arxiv

ARXIV_ABS_URL = "https://arxiv.org/abs/"


def _build_query(filters):
    parts = []
    for f in filters:
        if " " in f:
            parts.append(f'"{f}"')
        else:
            parts.append(f)
    return " OR ".join(parts)


def _strip_version(paper_id):
    pos = paper_id.find("v")
    return paper_id[:pos] if pos != -1 else paper_id


def fetch_papers(keywords_config, max_results):
    papers = []
    seen_ids = set()
    client = arxiv.Client()

    for topic, cfg in keywords_config.items():
        filters = cfg.get("filters", [])
        if not filters:
            continue
        query = _build_query(filters)
        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.SubmittedDate,
        )

        try:
            for result in client.results(search):
                paper_id = _strip_version(result.get_short_id())
                if paper_id in seen_ids:
                    continue
                seen_ids.add(paper_id)

                authors = ", ".join(str(a) for a in result.authors)
                first_author = str(result.authors[0]) if result.authors else ""

                logging.info("Fetched [%s] %s | %s", topic, paper_id, result.title)

                papers.append({
                    "paper_id": paper_id,
                    "title": result.title,
                    "authors": authors,
                    "first_author": first_author,
                    "abstract": result.summary.replace("\n", " "),
                    "url": f"{ARXIV_ABS_URL}{paper_id}",
                    "updated": result.updated.date().isoformat(),
                    "topic": topic,
                })
        except Exception:
            logging.exception("Failed to fetch papers for topic: %s", topic)

    return papers
