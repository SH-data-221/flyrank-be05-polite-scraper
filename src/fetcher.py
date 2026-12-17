"""Polite fetching with a local HTML cache.

Every real request: honest user-agent, timeout, status check, >= 0.5 s between requests.
Cached pages never touch the network, so they need no delay.
"""
from __future__ import annotations

import hashlib
import logging
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import requests

USER_AGENT = "FlyRankInternshipA9/1.0 (+https://github.com/SH-data-221/flyrank-be05-polite-scraper)"
TIMEOUT_SECONDS = 10
MIN_DELAY_SECONDS = 0.6
RETRYABLE = {500, 502, 503, 504}

log = logging.getLogger("scraper")


class FetchError(Exception):
    """A page could not be fetched; the run should log it and move on."""


@dataclass
class Fetcher:
    cache_dir: Path = Path("cache")
    stats: dict = field(default_factory=lambda: {"pages_fetched": 0, "cache_hits": 0, "retries": 0})

    def __post_init__(self) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self._last_request = 0.0

    def cache_path(self, url: str) -> Path:
        tail = url.rstrip("/").split("books.toscrape.com/")[-1]
        tail = tail.replace("catalogue/", "").replace("/index.html", "").replace(".html", "")
        slug = re.sub(r"[^a-z0-9]+", "-", tail.lower()).strip("-") or "home"
        if slug.startswith("page-"):
            slug = "catalogue-" + slug
        digest = hashlib.sha1(url.encode()).hexdigest()[:8]
        return self.cache_dir / f"{slug}-{digest}.html"

    def _wait_politely(self) -> None:
        elapsed = time.monotonic() - self._last_request
        if elapsed < MIN_DELAY_SECONDS:
            time.sleep(MIN_DELAY_SECONDS - elapsed)

    def get(self, url: str) -> str:
        """Return the HTML for url, from cache if possible. Raises FetchError on failure."""
        path = self.cache_path(url)
        if path.exists():
            html = path.read_text(encoding="utf-8")
            self.stats["cache_hits"] += 1
            log.info("CACHE HIT %s (%d bytes)", url, len(html))
            return html

        for attempt in (1, 2):  # one retry, only for timeouts and 5xx
            self._wait_politely()
            try:
                resp = self.session.get(url, timeout=TIMEOUT_SECONDS)
            except requests.Timeout:
                status = "timeout"
            except requests.RequestException as exc:
                raise FetchError(f"{url}: {exc}") from exc
            else:
                status = resp.status_code
            finally:
                self._last_request = time.monotonic()

            if status == 200:
                resp.encoding = "utf-8"
                html = resp.text
                path.write_text(html, encoding="utf-8")
                self.stats["pages_fetched"] += 1
                log.info("FETCH %s -> 200 (%d bytes)", url, len(html))
                return html
            if (status == "timeout" or status in RETRYABLE) and attempt == 1:
                self.stats["retries"] += 1
                log.warning("FETCH %s -> %s, retrying once", url, status)
                time.sleep(1.0)
                continue
            # 404, 403 and everything else: never retry
            raise FetchError(f"{url}: HTTP {status}")
        raise FetchError(f"{url}: failed after retry")
