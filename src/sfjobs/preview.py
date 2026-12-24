"""Inspect Salesforce mentions in a live sample without updating weekly data."""
from __future__ import annotations

import sys

from .common import http_get, safe_name
from .taxonomy import get_taxonomy


def sample_jobs():
    params = {"limit": 100}
    jobs = {}
    snapshot = None
    while True:
        response = http_get("https://api.thejobsapi.com/v1/demo/jobs", params=params)
        if response is None or response.status_code != 200:
            raise ValueError("Could not fetch the sample")
        page = response.json()
        sample = page["sample"]
        current = (sample["refreshed_at"], sample["size"])
        if snapshot is None:
            snapshot = current
        if current != snapshot:
            raise ValueError("Sample refreshed during preview, please retry")
        before = len(jobs)
        for job in page["jobs"]:
            jobs[job["id"]] = job
        cursor = page.get("next_cursor")
        if not cursor and len(jobs) == sample["size"]:
            return jobs.values()
        if not cursor or len(jobs) <= before or len(jobs) >= sample["size"]:
            raise ValueError("Incomplete or inconsistent sample")
        params = {"limit": 100, "cursor": cursor}


def main():
    taxonomy = get_taxonomy()
    try:
        jobs = sample_jobs()
    except (ValueError, KeyError, TypeError) as exc:
        sys.exit(f"Preview unavailable: {exc}")

    mentions = matches = 0
    for job in jobs:
        title = job["title"]
        text = job.get("description_text") or ""
        if not taxonomy.is_relevant(f"{title}\n{text}"):
            continue
        mentions += 1
        result = taxonomy.classify(title, text)
        if result["relevant"]:
            matches += 1
            label = ", ".join(taxonomy.label(key) for key in result["clouds"])
        else:
            label = "excluded"
        print(f"[{label}] {safe_name(title)}")
    print(f"US postings: {len(jobs)} | Keyword hits: {mentions} | Ecosystem matches among hits: {matches}")


if __name__ == "__main__":
    main()
