"""HTML -> data. Pure functions (no network), so they are easy to test with fixtures."""
from __future__ import annotations

from urllib.parse import urljoin

from bs4 import BeautifulSoup


def parse_catalogue(html: str, page_url: str) -> tuple[list[str], str | None]:
    """Return (absolute book URLs on this page, absolute URL of the 'next' page or None)."""
    soup = BeautifulSoup(html, "html.parser")
    links = [urljoin(page_url, a["href"]) for a in soup.select("article.product_pod h3 a[href]")]
    nxt = soup.select_one("ul.pager li.next a[href]")
    return links, (urljoin(page_url, nxt["href"]) if nxt else None)


def dedupe(urls: list[str]) -> list[str]:
    """Remove duplicates, keeping first-seen order."""
    return list(dict.fromkeys(urls))


def _text(node) -> str | None:
    return " ".join(node.get_text(" ", strip=True).split()) if node else None


def parse_book(html: str, product_url: str, source_page: str, fetched_at: str) -> dict:
    """Extract the eight raw fields from a book detail page. Selectors stay inside the product area."""
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("article.product_page") or soup
    info = main.select_one("div.product_main") or main
    rating = info.select_one("p.star-rating")
    rating_text = next((c for c in (rating.get("class", []) if rating else []) if c != "star-rating"), None)
    description_heading = main.select_one("#product_description")
    description = _text(description_heading.find_next_sibling("p")) if description_heading else None
    return {
        "title": _text(info.select_one("h1")),
        "product_url": product_url,
        "price_text": _text(info.select_one("p.price_color")),
        "availability_text": _text(info.select_one("p.availability")),
        "rating_text": rating_text,
        "description": description or None,
        "source_page": source_page,
        "fetched_at": fetched_at,
    }
