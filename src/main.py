"""Stage 1: fetch the first catalogue page once, then read it from the cache."""
import logging

from src.fetcher import Fetcher

START_URL = "https://books.toscrape.com/catalogue/page-1.html"

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)-7s %(message)s")
    Fetcher().get(START_URL)
