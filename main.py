
import json
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

BASE_URL = "https://eroteve.com"
CATEGORY_URL = BASE_URL + "/tv/"
MAX_PAGES = 4

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; PlaylistCatalog/1.0)"
}

def clean_name(value):
    value = re.sub(r"\s+\d+(?:\.\d+)?K.*$", "", value)
    value = re.sub(r"\s+\d+%", "", value)
    return value.strip()


def get_page(url):
    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def get_channels():
    channels = {}

    for page in range(1, MAX_PAGES + 1):
        if page == 1:
            url = CATEGORY_URL
        else:
            url = f"{CATEGORY_URL}page/{page}/"

        try:
            soup = get_page(url)
        except requests.RequestException as error:
            print(f"Page unavailable: {url} - {error}")
            continue

        for link in soup.find_all("a", href=True):
            name = clean_name(
                link.get_text(" ", strip=True)
            )

            href = urljoin(BASE_URL, link["href"])
            parsed = urlparse(href)

            if parsed.netloc != urlparse(BASE_URL).netloc:
                continue

            if not name or len(name) > 100:
                continue

            # Only consider channel-like listing titles.
            if not re.search(r"\b(live|tv)\b", name, re.I):
                continue

            if "/page/" in parsed.path:
                continue

            if parsed.path.rstrip("/") in ("", "/tv"):
                continue

            logo = None
            image = link.find("img")

            if image:
                logo = (
                    image.get("data-src")
                    or image.get("src")
                )

                if logo:
                    logo = urljoin(BASE_URL, logo)

            channels[href] = {
                "name": name,
                "page_url": href,
                "logo": logo,
                "category": "Live TV"
            }

    return sorted(
        channels.values(),
        key=lambda item: item["name"].lower()
    )


def make_outputs(channels):
    data = {
        "source": CATEGORY_URL,
        "updated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_channels": len(channels),
        "channels": channels
    }

    Path("playlist.json").write_text(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    # Only manually approved playable streams are included.
    approved_file = Path("authorized_streams.json")

    approved = []

    if approved_file.exists():
        approved = json.loads(
            approved_file.read_text(encoding="utf-8")
        )

    channel_lookup = {
        channel["page_url"]: channel
        for channel in channels
    }

    lines = ["#EXTM3U"]

    for stream in approved:
        channel = channel_lookup.get(
            stream.get("page_url")
        )

        stream_url = stream.get("stream_url", "")

        if not channel or not stream_url.startswith("https://"):
            continue

        name = channel["name"]
        logo = channel.get("logo") or ""

        lines.append(
            f'#EXTINF:-1 tvg-logo="{logo}" '
            f'group-title="Live TV",{name}'
        )
        lines.append(stream_url)

    Path("playlist.m3u").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8"
    )

    print("Channels discovered:", len(channels))
    print("Approved playable streams:", len(approved))


def main():
    channels = get_channels()

    if not channels:
        raise RuntimeError(
            "No channels found. Check source access or page structure."
        )

    make_outputs(channels)


if __name__ == "__main__":
    main()
    
