from __future__ import annotations

import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "https://www.shl.com"
LIST_URL = "https://www.shl.com/products/product-catalog/?start={start}&type=1"
OUT = Path(__file__).resolve().parent.parent / "data" / "catalog.json"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/121 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml",
}
TIMEOUT = (8, 20)


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def between(text: str, start: str, *ends: str) -> str:
    pos = text.find(start)
    if pos < 0:
        return ""
    pos += len(start)
    end_positions = [text.find(end, pos) for end in ends if text.find(end, pos) >= 0]
    end = min(end_positions) if end_positions else len(text)
    return clean(text[pos:end])


def fetch(session: requests.Session, url: str) -> str:
    last_error: Exception | None = None
    for _ in range(3):
        try:
            response = session.get(url, headers=HEADERS, timeout=TIMEOUT)
            response.raise_for_status()
            return response.text
        except requests.RequestException as exc:
            last_error = exc
    raise RuntimeError(f"Could not fetch {url}: {last_error}")


def parse_listing(html: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table")
    if not table:
        return []
    rows = []
    for tr in table.find_all("tr"):
        link = tr.find("a", href=True)
        if not link:
            continue
        cells = [clean(td.get_text(" ", strip=True)) for td in tr.find_all("td")]
        rows.append(
            {
                "name": clean(link.get_text(" ", strip=True)),
                "url": urljoin(BASE, link["href"]),
                "test_type": cells[-1] if cells else "",
            }
        )
    return rows


def parse_detail(html: str, seed: dict[str, str]) -> dict[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text("\n", strip=True)
    name = clean(soup.find("h1").get_text(" ", strip=True)) if soup.find("h1") else seed["name"]
    description = between(text, "Description", "Job levels", "Languages", "Assessment length")
    job_levels = between(text, "Job levels", "Languages", "Assessment length", "Test Type:")
    languages = between(text, "Languages", "Assessment length", "Test Type:")
    duration = between(text, "Assessment length", "Test Type:", "Remote Testing:")
    test_type = between(text, "Test Type:", "Remote Testing:", "Downloads") or seed.get("test_type", "")
    test_type = clean(" ".join(re.findall(r"\b[A-Z]\b", test_type))) or seed.get("test_type", "")
    return {
        "name": name,
        "url": seed["url"],
        "test_type": test_type,
        "description": description,
        "job_levels": job_levels,
        "languages": languages,
        "duration": duration,
    }


def scrape() -> list[dict[str, str]]:
    session = requests.Session()
    session.trust_env = False
    seeds: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    for start in range(0, 384, 12):
        rows = parse_listing(fetch(session, LIST_URL.format(start=start)))
        if not rows:
            break
        for row in rows:
            if row["url"] not in seen_urls:
                seeds.append(row)
                seen_urls.add(row["url"])

    def detail(seed: dict[str, str]) -> dict[str, str]:
        local = requests.Session()
        local.trust_env = False
        try:
            return parse_detail(fetch(local, seed["url"]), seed)
        except Exception as exc:
            print(f"warning: failed detail {seed['url']}: {exc}")
            return {**seed, "description": "", "job_levels": "", "languages": "", "duration": ""}

    records = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(detail, seed) for seed in seeds]
        for i, future in enumerate(as_completed(futures), 1):
            records.append(future.result())
            if i % 25 == 0:
                print(f"scraped {i}/{len(seeds)}")
    records.sort(key=lambda item: item["name"].lower())
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape SHL Individual Test Solutions catalog.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-scrape even when data/catalog.json already exists.",
    )
    args = parser.parse_args()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists() and not args.force:
        records = json.loads(OUT.read_text(encoding="utf-8"))
        print(f"Using existing {OUT} with {len(records)} records.")
        print("Run python scripts\\scrape_catalog.py --force to refresh it from SHL.")
        return

    records = scrape()
    OUT.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(records)} Individual Test Solutions to {OUT}")


if __name__ == "__main__":
    main()
