"""Stage 3: open every discovered book page and extract its raw record."""
import json
import logging
from datetime import datetime, timezone

from src.fetcher import Fetcher
from src.parse import dedupe, parse_book, parse_catalogue

START_URL = "https://books.toscrape.com/catalogue/page-1.html"
MAX_CATALOGUE_PAGES = 3


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def discover(fetcher: Fetcher):
    url, pages, found = START_URL, [], []
    while url and len(pages) < MAX_CATALOGUE_PAGES:
        links, nxt = parse_catalogue(fetcher.get(url), url)
        pages.append(url)
        found.extend((link, url) for link in links)
        url = nxt
    return pages, found


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(levelname)-7s %(message)s")
    fetcher = Fetcher()
    pages, found = discover(fetcher)
    source_of = {}
    for u, src in found:
        source_of.setdefault(u, src)
    raw = [parse_book(fetcher.get(u), u, source_of[u], now()) for u in dedupe([u for u, _ in found])]
    print(json.dumps(raw[0], indent=2, ensure_ascii=False))
    print(f"detail_pages={len(raw)}")
