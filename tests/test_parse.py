from pathlib import Path

import pytest
from pydantic import ValidationError

from src.models import normalize, parse_price
from src.parse import dedupe, parse_book, parse_catalogue

FIX = Path(__file__).parent / "fixtures"
PAGE = "https://books.toscrape.com/catalogue/page-1.html"
URL = "https://books.toscrape.com/catalogue/x_1/index.html"


def test_price_normalization():
    assert parse_price("£51.77") == 51.77
    assert parse_price("Â£51.77") == 51.77
    with pytest.raises(ValueError):
        parse_price("free")


def test_relative_links_become_absolute():
    html = '<article class="product_pod"><h3><a href="a-light_1000/index.html">x</a></h3></article>' \
           '<ul class="pager"><li class="next"><a href="page-2.html">next</a></li></ul>'
    links, nxt = parse_catalogue(html, PAGE)
    assert links == ["https://books.toscrape.com/catalogue/a-light_1000/index.html"]
    assert nxt == "https://books.toscrape.com/catalogue/page-2.html"


def test_missing_description_is_null_and_whitespace_is_cleaned():
    raw = parse_book((FIX / "book_no_description.html").read_text(encoding="utf-8"), URL, PAGE, "2026-01-01T00:00:00Z")
    assert raw["description"] is None
    assert raw["title"] == "A Book Without Words"
    book = normalize(raw)
    assert (book.price_gbp, book.stock_count, book.rating) == (12.5, 3, 4)


def test_duplicate_urls_count_once():
    assert dedupe([URL, PAGE, URL]) == [URL, PAGE]


def test_malformed_fixture_is_rejected():
    raw = parse_book((FIX / "book_malformed.html").read_text(encoding="utf-8"), URL, PAGE, "2026-01-01T00:00:00Z")
    with pytest.raises((ValueError, ValidationError)):
        normalize(raw)
