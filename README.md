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
