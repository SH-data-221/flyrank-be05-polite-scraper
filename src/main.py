"""The polite scraper - FlyRank BE-05 (W5 A9).

Pipeline: discover 3 catalogue pages -> fetch 60 book pages -> extract -> normalize -> validate ->
store (output/books.json, output/errors.json) -> report (output/run-report.json).

Run:  python -m src.main            (add --inject-broken to prove a bad page is survived)
"""
from __future__ import annotations

import argparse
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

from pydantic import ValidationError

from src.fetcher import FetchError, Fetcher
from src.models import normalize
from src.parse import dedupe, parse_book, parse_catalogue

START_URL = "https://books.toscrape.com/catalogue/page-1.html"
MAX_CATALOGUE_PAGES = 3
BROKEN_URL = "https://books.toscrape.com/catalogue/this-book-does-not-exist_9999/index.html"
OUT = Path("output")

log = logging.getLogger("scraper")


def iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def discover(fetcher: Fetcher, failed: list) -> tuple[list[str], list[tuple[str, str]]]:
    """Follow the catalogue's own 'next' link for up to 3 pages."""
    url, pages, found = START_URL, [], []
    while url and len(pages) < MAX_CATALOGUE_PAGES:
        try:
            links, nxt = parse_catalogue(fetcher.get(url), url)
        except FetchError as exc:
            log.error("Catalogue page failed: %s", exc)
            failed.append({"url": url, "reason": str(exc)})
            break
        pages.append(url)
        found.extend((link, url) for link in links)
        url = nxt
    return pages, found


def run(inject_broken: bool = False) -> dict:
    started = time.time()
    fetcher = Fetcher()
    failed_pages: list[dict] = []

    pages, found = discover(fetcher, failed_pages)
    source_of: dict[str, str] = {}
    for url, src in found:
        source_of.setdefault(url, src)
    urls = dedupe([u for u, _ in found])
    discovered, unique = len(found), len(urls)
    if inject_broken:
        urls.append(BROKEN_URL)
        source_of[BROKEN_URL] = "injected-for-testing"

    books: dict[str, dict] = {}  # keyed by canonical URL -> a rerun can never duplicate
    errors: list[dict] = []
    for url in urls:
        try:
            html = fetcher.get(url)
        except FetchError as exc:  # one bad page is logged and skipped
            log.error("Skipping page: %s", exc)
            failed_pages.append({"url": url, "reason": str(exc)})
            continue
        fetched_at = iso(fetcher.cache_path(url).stat().st_mtime)  # when the page really came from the site
        raw = parse_book(html, url, source_of[url], fetched_at)
        try:
            book = normalize(raw)
        except (ValueError, ValidationError) as exc:
            errors.append({"product_url": url, "raw": raw, "reason": str(exc)})
            continue
        books[book.product_url] = book.model_dump()

    OUT.mkdir(exist_ok=True)
    records = sorted(books.values(), key=lambda b: b["product_url"])
    (OUT / "books.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT / "errors.json").write_text(json.dumps(errors, indent=2, ensure_ascii=False), encoding="utf-8")

    report = {
        "started_at": iso(started),
        "duration_seconds": round(time.time() - started, 2),
        "catalogue_pages": len(pages),
        "discovered": discovered,
        "unique_urls": unique,
        "pages_fetched": fetcher.stats["pages_fetched"],
        "cache_hits": fetcher.stats["cache_hits"],
        "retries": fetcher.stats["retries"],
        "valid_records": len(records),
        "invalid_records": len(errors),
        "failed_pages": len(failed_pages),
        "failures": failed_pages,
    }
    (OUT / "run-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Politely scrape the first 3 catalogue pages of books.toscrape.com")
    parser.add_argument("--inject-broken", action="store_true", help="add one made-up book URL to prove failures are survived")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s")
    report = run(args.inject_broken)
    print(
        f"catalogue_pages={report['catalogue_pages']} unique_urls={report['unique_urls']} "
        f"valid={report['valid_records']} invalid={report['invalid_records']} "
        f"failed_pages={report['failed_pages']} fetched={report['pages_fetched']} cache_hits={report['cache_hits']}"
    )


if __name__ == "__main__":
    main()
