import os
import re
import requests

from pathlib import Path
from urllib.parse import urljoin
from datetime import datetime, timezone
from collections import defaultdict


# ==========================================
# LAL TV ADVANCED PLAYLIST
# MADE BY: KALLYAN BISWAS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

OUTPUT = BASE_DIR / "Lal/kb/IPTVLINKS/lol.m3u"

API_URL = "https://bdixbd.net/watch/list"

BASE_URL = "https://bdixbd.net/"

# Authorized playback URLs supplied separately.
STREAM_MAP = os.getenv("AUTHORIZED_STREAM_MAP", "")

SOCIAL = {
    "FACEBOOK": "https://www.facebook.com/kallyan.biswas.29",
    "TELEGRAM": "https://t.me/iptvlinksm3u8",
    "GROUP": "https://t.me/+3jQXyzee8EBiMjE1"
}

PERMANENT = {
    "name": "IPTV LINKS",
    "group": "IPTV LINKS",
    "logo": "https://raw.githubusercontent.com/Mrbotrx/Mrbotrx/refs/heads/main/IPTV_LINKS_LOGO.jpg",
    "url": "https://github.com/Mrbotrx/Mrbotrx/raw/refs/heads/main/IPTV_LINKS_VIDEO.mp4"
}

session = requests.Session()

session.headers.update({
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json"
})


# ==========================================
# HELPERS
# ==========================================

def clean(value):

    return re.sub(
        r"[\r\n]",
        " ",
        str(value or "")
    ).strip()


def logo_url(path):

    if not path:
        return ""

    return urljoin(BASE_URL, path)


# ==========================================
# FETCH API
# ==========================================

def fetch_channels():

    try:

        response = session.get(
            API_URL,
            timeout=25
        )

        response.raise_for_status()

        data = response.json()

        if isinstance(data, list):
            return data

        if isinstance(data, dict):

            for key in [
                "channels",
                "data",
                "results",
                "items"
            ]:

                if isinstance(data.get(key), list):
                    return data[key]

        return []

    except Exception as error:

        print("API ERROR:", error)

        return []


# ==========================================
# AUTHORIZED STREAM MAP
# ==========================================

def load_streams():

    if not STREAM_MAP:
        return {}

    try:

        import json

        data = json.loads(STREAM_MAP)

        if isinstance(data, dict):
            return data

    except Exception as error:

        print("STREAM MAP ERROR:", error)

    return {}


# ==========================================
# PROCESS CHANNELS
# ==========================================

def process_channels(raw, streams):

    channels = []

    seen = set()

    for item in raw:

        channel_id = clean(item.get("id"))

        name = clean(item.get("name"))

        group = clean(
            item.get("group") or "Other"
        )

        logo = logo_url(
            item.get("logo")
        )

        online = item.get("online")

        if not channel_id or not name:
            continue

        if online is False:
            continue

        stream = streams.get(channel_id, "")

        if not stream:
            continue

        if not stream.startswith("https://"):
            continue

        if stream in seen:
            continue

        seen.add(stream)

        channels.append({
            "id": channel_id,
            "name": name,
            "group": group,
            "logo": logo,
            "url": stream
        })

    return channels


# ==========================================
# CHECK WORKING STREAM
# ==========================================

def check_stream(channel):

    try:

        response = requests.get(
            channel["url"],
            headers={
                "User-Agent": "Mozilla/5.0"
            },
            timeout=12,
            stream=True
        )

        status = response.status_code

        response.close()

        return channel if status == 200 else None

    except requests.RequestException:

        return None


# ==========================================
# HEADER
# ==========================================

def make_header(total):

    updated = datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%d %H:%M UTC")

    return "\n".join([

        "#EXTM3U",
        "#EXTENC:UTF-8",
        "# ==================================",
        "# LAL TV ADVANCED IPTV PLAYLIST",
        "# MADE BY: KALLYAN BISWAS",
        "# ==================================",
        f"#TOTAL CHANNELS: {total}",
        f"#LAST UPDATE: {updated}",
        f"#FACEBOOK: {SOCIAL['FACEBOOK']}",
        f"#TELEGRAM: {SOCIAL['TELEGRAM']}",
        f"#TELEGRAM GROUP: {SOCIAL['GROUP']}",
        "#STATUS: AUTO UPDATED",
        ""
    ])


# ==========================================
# WRITE PLAYLIST
# ==========================================

def write_playlist(channels):

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    all_channels = [PERMANENT] + channels

    lines = [
        make_header(len(all_channels))
    ]

    for channel in all_channels:

        name = clean(channel["name"])

        group = clean(channel["group"])

        logo = channel["logo"]

        stream = channel["url"]

        lines.append(
            f'#EXTINF:-1 '
            f'tvg-id="" '
            f'tvg-name="{name}" '
            f'tvg-logo="{logo}" '
            f'group-title="{group}",'
            f'{name}'
        )

        lines.append(stream)

        lines.append("")

    OUTPUT.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    print("TOTAL:", len(all_channels))
    print("OUTPUT:", OUTPUT)


# ==========================================
# MAIN
# ==========================================

def main():

    print("LAL TV GENERATOR STARTED")

    raw = fetch_channels()

    if not raw:

        print("API EMPTY")

        return

    print("API CHANNELS:", len(raw))

    streams = load_streams()

    channels = process_channels(
        raw,
        streams
    )

    print("AUTHORIZED CHANNELS:", len(channels))

    from concurrent.futures import ThreadPoolExecutor

    working = []

    with ThreadPoolExecutor(max_workers=10) as executor:

        for result in executor.map(check_stream, channels):

            if result:

                working.append(result)

                print("[ONLINE]", result["name"])

    working.sort(
        key=lambda x: (
            x["group"].lower(),
            x["name"].lower()
        )
    )

    write_playlist(working)


if __name__ == "__main__":

    main()
