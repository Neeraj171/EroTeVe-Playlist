
import json
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from pathlib import Path

WEBSITE_URL = "https://eroteve.com/"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

def get_channels():
    response = requests.get(
        WEBSITE_URL,
        headers=HEADERS,
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    channels = []

    # Collect publicly displayed channel metadata only.
    for item in soup.select("a"):
        name = item.get_text(" ", strip=True)
        href = item.get("href", "")

        if name and href and len(name) < 100:
            channels.append({
                "name": name,
                "page_url": requests.compat.urljoin(
                    WEBSITE_URL, href
                )
            })

    # Remove duplicate entries.
    unique = {
        channel["page_url"]: channel
        for channel in channels
    }

    return list(unique.values())


def main():
    channels = get_channels()

    data = {
        "updated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "source": WEBSITE_URL,
        "channels": channels
    }

    Path("playlist.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    # No stream URLs are invented.
    lines = ["#EXTM3U"]

    for channel in channels:
        lines.append(
            f'#EXTINF:-1,{channel["name"]}'
        )
        lines.append(channel["page_url"])

    Path("playlist.m3u").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8"
    )

    print(f"Processed {len(channels)} public links.")


if __name__ == "__main__":
    main()
