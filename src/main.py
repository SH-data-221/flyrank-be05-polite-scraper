"""Stage 2: discover the first three catalogue pages by following the site's own 'next' link."""
import logging

from src.fetcher import Fetcher
from src.parse import dedupe, parse_catalogue

START_URL = "https://books.toscrape.com/catalogue/page-1.html"
MAX_CATALOGUE_PAGES = 3


def discover(fetcher: Fetcher):
    url, pages, found = START_URL, [], []
    while url and len(pages) < MAX_CATALOGUE_PAGES:
        links, nxt = parse_catalogue(fetcher.get(url), url)
        pages.append(url)
        found.extend((link, url) for link in links)
        url = nxt
    return pages, found


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)-7s %(message)s")
    pages, found = discover(Fetcher())
    unique = dedupe([u for u, _ in found])
    print(f"catalogue_pages={len(pages)} discovered={len(found)} unique_urls={len(unique)}")
