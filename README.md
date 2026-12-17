# The polite scraper — FlyRank BE-05 (W5 · A9)

## Target classification

- **Site:** [Books to Scrape](https://books.toscrape.com/) — part of [toscrape.com](https://toscrape.com/), which
  describes itself as a sandbox built for people to practise web scraping. That statement is the permission this
  project relies on.
- **robots.txt:** requested `https://books.toscrape.com/robots.txt` once on 2026-12-17 → HTTP 404:
  **no robots file found**. A missing file is not permission; the sandbox statement is.
- **Scope:** only the first **3 catalogue pages** (60 books) and those 60 book detail pages — nothing else.
- **Data collected:** title, product URL, price, availability, star rating and description of each book, plus where
  and when each fact was fetched.
- **Why this is appropriate:** it is a public practice site made for exactly this, the scope is tiny, and no personal
  data is involved.

I will not reuse this code on another site without checking its rules and terms first.

## What it does

```
discover 3 catalogue pages -> fetch 60 book pages -> extract -> normalize -> validate -> store -> report
```

It follows the catalogue's own "next" link (pages 1 → 2 → 3, then stops), visits all 60 book pages, turns messy
HTML into clean, schema-checked JSON and ends every run with an honest report.

## Run it

Lane: **Python 3.10+** with Requests, Beautiful Soup and Pydantic.

```bash
pip install -r requirements.txt
python -m src.main
```

Outputs: `output/books.json` (60 records), `output/errors.json` (rejected records + reason),
`output/run-report.json`. To prove one broken page cannot kill the run: `python -m src.main --inject-broken`.
Tests: `python -m pytest`.

## Project layout

| File | Job |
|---|---|
| `src/fetcher.py` | polite HTTP: user-agent, timeout, status check, delay, one retry, local cache |
| `src/parse.py` | HTML → raw fields (pure functions, no network) |
| `src/models.py` | Pydantic schema + normalization (`"£51.77"` → `51.77`) |
| `src/main.py` | the pipeline, storage and run report |
| `tests/` | 5 unit tests with HTML fixtures (price, relative→absolute URL, missing description, duplicates, malformed page) |

## Record schema

Raw text and clean value live side by side. `product_url` is the canonical identity.

| Field | Type | Notes |
|---|---|---|
| `product_url` | string | absolute `https://` URL, unique key |
| `title` | string | required, non-empty |
| `price_text` / `price_gbp` | string / float | `"£51.77"` → `51.77` (> 0) |
| `availability_text` / `in_stock` / `stock_count` | string / bool / int? | `"In stock (22 available)"` → `true`, `22` |
| `rating_text` / `rating` | "One".."Five" / int 1–5 | from the `star-rating` CSS class |
| `description` | string or `null` | `null` when the page has none — never invented |
| `source_page` | string | the catalogue page the book was found on (provenance) |
| `fetched_at` | ISO-8601 UTC | when the page was actually downloaded (provenance) |

A record that fails validation goes to `errors.json` with the reason and never reaches `books.json`.
Because records are keyed by `product_url` and the file is rewritten each run, a rerun gives the same 60 records,
not 120 (idempotency).

## Politeness rules

- **User-agent:** `FlyRankInternshipA9/1.0 (+https://github.com/SH-data-221/flyrank-be05-polite-scraper)`
- **Delay:** at least 0.6 s between real requests (cached pages need none).
- **Timeout:** 10 s per request; the status code is checked before parsing — only `200` is HTML.
- **Retries:** one retry after a timeout or a 5xx; **never** retry a `404` or `403`.
- **Cache:** every page is saved in `cache/` (git-ignored); development reruns read it instead of the site.
  A full rerun makes 0 network requests (`cache_hits: 63`).

## Proof — a real `run-report.json` (clean, uncached run)

```json
{
  "started_at": "2026-12-17T02:31:14Z",
  "duration_seconds": 52.47,
  "catalogue_pages": 3,
  "discovered": 60,
  "unique_urls": 60,
  "pages_fetched": 63,
  "cache_hits": 0,
  "retries": 0,
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 0,
  "failures": []
}
```

With `--inject-broken` (one made-up book URL added), the run still finishes with 60 valid records and
`"failed_pages": 1` — see [`output/run-report-broken-url-test.json`](output/run-report-broken-url-test.json).

**Why no browser?** The book data is already in the HTML the server sends, so a headless browser would only add
time and memory without adding any data.

## One honest limitation

The cache never expires: if a price changes on the site, the scraper keeps reading the old saved page until
`cache/` is deleted. A production version would store a fetch date per page and refresh after a set age.

## Ethics note

Use an official API whenever one exists. Never bypass logins, paywalls, CAPTCHAs or blocks. Collect only the data you
actually need, identify yourself honestly, and keep the load on the site as small as possible.
