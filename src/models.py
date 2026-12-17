"""The record schema and the raw -> clean normalization."""
from __future__ import annotations

import re
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

RATINGS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


class Book(BaseModel):
    """A finished, validated record. Raw text and clean value live side by side."""

    product_url: str = Field(description="Canonical URL - the record's identity")
    title: str = Field(min_length=1)
    price_text: str
    price_gbp: float = Field(gt=0)
    availability_text: str
    in_stock: bool
    stock_count: Optional[int] = Field(default=None, ge=0)
    rating_text: Literal["One", "Two", "Three", "Four", "Five"]
    rating: int = Field(ge=1, le=5)
    description: Optional[str] = None
    source_page: str
    fetched_at: str

    @field_validator("product_url", "source_page")
    @classmethod
    def must_be_absolute_https(cls, v: str) -> str:
        if not v.startswith("https://"):
            raise ValueError("URL must be absolute and start with https://")
        return v


def parse_price(text: str | None) -> float:
    """'£51.77' -> 51.77 (also copes with the mis-decoded 'Â£51.77')."""
    if not text:
        raise ValueError("missing price")
    match = re.search(r"\d+(?:\.\d+)?", text.replace(",", ""))
    if not match:
        raise ValueError(f"no number in price {text!r}")
    return float(match.group())


def parse_stock(text: str | None) -> tuple[bool, Optional[int]]:
    """'In stock (22 available)' -> (True, 22)."""
    if not text:
        raise ValueError("missing availability")
    count = re.search(r"\((\d+) available\)", text)
    return text.lower().startswith("in stock"), int(count.group(1)) if count else None


def normalize(raw: dict) -> Book:
    """Raw record -> validated Book. Raises ValueError / ValidationError on bad input."""
    in_stock, stock_count = parse_stock(raw.get("availability_text"))
    return Book(
        **raw,
        price_gbp=parse_price(raw.get("price_text")),
        in_stock=in_stock,
        stock_count=stock_count,
        rating=RATINGS.get(raw.get("rating_text") or "", 0),
    )
