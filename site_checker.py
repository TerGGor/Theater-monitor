import hashlib
import json
import csv
import os
from datetime import datetime
from typing import Dict, List, Tuple

import requests
from bs4 import BeautifulSoup, Tag


# ---------- CONFIG ----------

DEFAULT_TIMEOUT = 15  # seconds
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


# ---------- HELPERS ----------

def load_theater_urls(config_path: str) -> List[str]:
    """
    Load list of theater URLs from theaters.json.

    Supports two formats:

    1) Old format (simple list):
       [
         "https://www.broadway.com/",
         "https://www.playbill.com/"
       ]

    2) New format (object with key "theaters"):
       {
         "theaters": [
           "https://www.broadway.com/",
           {"url": "https://www.playbill.com/"}
         ]
       }
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"{config_path} not found")

    with open(config_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    urls: List[str] = []

    # Case 1: data is a simple list
    if isinstance(data, list):
        for item in data:
            if isinstance(item, str):
                urls.append(item)
            elif isinstance(item, dict):
                url = item.get("url")
                if url:
                    urls.append(url)
        return urls

    # Case 2: data is a dict with key "theaters"
    if isinstance(data, dict):
        theaters = data.get("theaters", [])
        for item in theaters:
            if isinstance(item, str):
                urls.append(item)
            elif isinstance(item, dict):
                url = item.get("url")
                if url:
                    urls.append(url)
        return urls

    # Unknown format
    raise ValueError("Unsupported format in theaters.json")

def fetch_html(url: str) -> str:
    """
    Download HTML from a URL.
    """
    headers = {"User-Agent": USER_AGENT}
    resp = requests.get(url, headers=headers, timeout=DEFAULT_TIMEOUT)
    resp.raise_for_status()
    return resp.text


def extract_meaningful_content(html: str) -> str:
    """
    Extract only the 'meaningful' content from HTML:
    - remove scripts, styles, iframes, headers, footers, navs
    - remove elements that look like ads, banners, cookie popups, etc.
    - return cleaned text for hashing
    """
    soup = BeautifulSoup(html, "lxml")

    # 1) Remove obvious noisy tags
    for tag in soup(["script", "style", "noscript", "iframe", "header", "footer", "nav"]):
        tag.decompose()

    noisy_keywords = [
        "cookie",
        "banner",
        "advert",
        "ads",
        "ad-",
        "popup",
        "modal",
        "overlay",
        "newsletter",
        "subscribe",
        "promo",
        "sponsor",
    ]

    # 2) Remove elements by class / id
    for el in list(soup.find_all(True)):  # True = all tags
        if not isinstance(el, Tag):
            continue

        try:
            attrs = getattr(el, "attrs", {}) or {}
            if not isinstance(attrs, dict):
                continue

            classes_attr = attrs.get("class")
            if isinstance(classes_attr, (list, tuple)):
                classes_str = " ".join(classes_attr).lower()
            elif isinstance(classes_attr, str):
                classes_str = classes_attr.lower()
            else:
                classes_str = ""

            el_id = attrs.get("id")
            if isinstance(el_id, str):
                el_id_str = el_id.lower()
            else:
                el_id_str = ""

            meta = f"{classes_str} {el_id_str}"

            if any(word in meta for word in noisy_keywords):
                el.decompose()

        except Exception:
            # Если что-то странное с элементом — просто пропускаем
            continue

    # 3) Extract visible text
    text = soup.get_text(separator="\n")

    # 4) Normalize whitespace
    lines = [line.strip() for line in text.splitlines()]
    non_empty = [line for line in lines if line]

    cleaned_text = "\n".join(non_empty)
    return cleaned_text


def compute_hash(html: str) -> str:
    """
    Compute SHA-256 hash of the 'meaningful' content of the page.
    We first clean HTML from noisy parts, then hash the cleaned text.
    """
    cleaned = extract_meaningful_content(html)
    return hashlib.sha256(cleaned.encode("utf-8")).hexdigest()


def load_state(state_path: str) -> Dict[str, str]:
    """
    Load last known hashes from JSON file.
    Format: { "url": "hash", ... }
    """
    if not os.path.exists(state_path):
        return {}
    with open(state_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(state_path: str, state: Dict[str, str]) -> None:
    """
    Save hashes to JSON file.
    """
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def log_changes(
    log_path: str,
    rows: List[Dict[str, str]],
) -> None:
    """
    Append rows to CSV log.
    """
    file_exists = os.path.exists(log_path)
    write_header = not file_exists or os.path.getsize(log_path) == 0

    with open(log_path, "a", encoding="utf-8", newline="") as f:
        fieldnames = ["timestamp", "url", "status", "hash"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)

        if write_header:
            writer.writeheader()

        for row in rows:
            writer.writerow(row)


def check_sites_and_log(
    urls: List[str],
    state_path: str = "site_state.json",
    log_path: str = "changes_log.csv",
) -> Tuple[List[str], int]:
    """
    Main function:
    - loads previous hashes
    - fetches each site
    - compares hashes
    - logs all checks
    - returns (list_of_changed_urls, total_checked)
    """
    previous_state = load_state(state_path)
    new_state: Dict[str, str] = previous_state.copy()

    changed_sites: List[str] = []
    total_checked = 0

    log_rows: List[Dict[str, str]] = []

    for url in urls:
        total_checked += 1
        print(f"\nChecking: {url}")

        try:
            html = fetch_html(url)
            content_hash = compute_hash(html)
        except Exception as e:
            print(f"  ⚠ Error fetching {url}: {e}")
            log_rows.append(
                {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "url": url,
                    "status": "error",
                    "hash": "",
                }
            )
            continue

        old_hash = previous_state.get(url)
        if old_hash is None:
            status = "first_check"
            print("  ℹ First time check.")
        elif old_hash == content_hash:
            status = "no_change"
            print("  ✅ No change.")
        else:
            status = "changed"
            print("  ⚠ Site changed since last check!")
            changed_sites.append(url)

        new_state[url] = content_hash

        log_rows.append(
            {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "url": url,
                "status": status,
                "hash": content_hash,
            }
        )

    # Save new state and log
    save_state(state_path, new_state)
    if log_rows:
        log_changes(log_path, log_rows)

    return changed_sites, total_checked