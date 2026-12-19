import os
import re
import requests

from datetime import datetime, timezone
from urllib.parse import urljoin, quote, urlencode

# ==========================================
# LAL TV ADVANCED IPTV PLAYLIST
# MADE BY: KALLYAN BISWAS
# ==========================================

API_URL = os.getenv("LAL_TV_API_URL", "").strip()

OUTPUT_FILE = "Lal/kb/IPTVLINKS/lol.m3u"

BASE_URL = "https://bdixbd.net"

LOGO = (
    "https://raw.githubusercontent.com/Mrbotrx/"
    "Mrbotrx/refs/heads/main/IPTV_LINKS_LOGO.jpg"
)

VIDEO = (
    "https://github.com/Mrbotrx/Mrbotrx/raw/refs/heads/main/"
    "IPTV_LINKS_VIDEO.mp4"
)

FACEBOOK = "https://www.facebook.com/kallyan.biswas.29"
TELEGRAM = "https://t.me/iptvlinksm3u8"
TELEGRAM_GROUP = "https://t.me/+3jQXyzee8EBiMjE1"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json"
}


# ==========================================
# FETCH API
# ==========================================

def fetch_api():

    if not API_URL:
        raise RuntimeError("LAL_TV_API_URL Secret Missing")

    print("[INFO] Connecting to private API...")

    response = requests.get(
        API_URL,
        headers=HEADERS,
        timeout=40
    )

    response.raise_for_status()

    data = response.json()

    print("[SUCCESS] API Connected")

    return data


# ==========================================
# FIND CHANNELS
# ==========================================

def find_channels(data):

    if isinstance(data, dict):

        channels = data.get("channels")

        if isinstance(channels, list):
            return channels

        for value in data.values():

            if isinstance(value, (dict, list)):

                result = find_channels(value)

                if result:
                    return result

    elif isinstance(data, list):

        if data and all(
            isinstance(x, dict) and "id" in x
            for x in data
        ):
            return data

        for item in data:

            result = find_channels(item)

            if result:
                return result

    return []


# ==========================================
# FIND TOKEN
# ==========================================

def find_token(data):

    token = os.getenv("PLAY_TOKEN", "").strip()

    if token:
        return token

    if isinstance(data, dict):

        value = data.get("token")

        if isinstance(value, str) and value.strip():
            return value.strip()

        for item in data.values():

            if isinstance(item, (dict, list)):

                result = find_token(item)

                if result:
                    return result

    elif isinstance(data, list):

        for item in data:

            result = find_token(item)

            if result:
                return result

    return None


# ==========================================
# CLEAN TEXT
# ==========================================

def clean_text(value):

    value = str(value or "").strip()

    return re.sub(r"[\r\n\t]+", " ", value)


# ==========================================
# LOGO URL
# ==========================================

def build_logo(path):

    if not path:
        return ""

    if path.startswith(("http://", "https://")):
        return path

    return urljoin(BASE_URL + "/", path.lstrip("/"))


# ==========================================
# PROCESS ONLINE CHANNELS
# ==========================================

def process_channels(channels):

    result = []
    seen = set()

    for channel in channels:

        if not isinstance(channel, dict):
            continue

        # ONLY API ONLINE CHANNELS
        if channel.get("online") is not True:
            continue

        channel_id = clean_text(channel.get("id"))
        name = clean_text(channel.get("name"))

        group = clean_text(
            channel.get("group") or "Others"
        )

        logo = build_logo(channel.get("logo"))

        if not channel_id or not name:
            continue

        if channel_id in seen:
            continue

        seen.add(channel_id)

        result.append({
            "id": channel_id,
            "name": name,
            "group": group,
            "logo": logo
        })

    return result


# ==========================================
# GENERATE PLAYLIST
# ==========================================

def generate_playlist(channels):

    now = datetime.now(timezone.utc)

    lines = [

        "#EXTM3U",
        "#EXTENC:UTF-8",

        "# ==================================",
        "# LAL TV ADVANCED IPTV PLAYLIST",
        "# MADE BY: KALLYAN BISWAS",
        "# ==================================",

        f"#TOTAL CHANNELS: {len(channels) + 1}",

        f"#LAST UPDATE: {now.strftime('%Y-%m-%d %H:%M UTC')}",

        f"#FACEBOOK: {FACEBOOK}",
        f"#TELEGRAM: {TELEGRAM}",
        f"#TELEGRAM GROUP: {TELEGRAM_GROUP}",

        "#STATUS: AUTO UPDATED",
        "#SOURCE: PRIVATE",
        "#FILTER: ONLINE ONLY",

        ""
    ]

    # PERMANENT IPTV LINKS

    lines.extend([

        f'#EXTINF:-1 tvg-id="" '
        f'tvg-name="IPTV LINKS" '
        f'tvg-logo="{LOGO}" '
        f'group-title="IPTV LINKS",IPTV LINKS',

        VIDEO,
        ""

    ])

    # CHANNEL ENTRIES
    # Playback URLs intentionally omitted until an
    # authorized playback URL integration is configured.

    for channel in channels:

        lines.append(
            f'#EXTINF:-1 '
            f'tvg-id="{channel["id"]}" '
            f'tvg-name="{channel["name"]}" '
            f'tvg-logo="{channel["logo"]}" '
            f'group-title="{channel["group"]}",'
            f'{channel["name"]}'
        )

        lines.append("")

    return "\n".join(lines)


# ==========================================
# SAVE PLAYLIST
# ==========================================

def save_playlist(content):

    os.makedirs(
        os.path.dirname(OUTPUT_FILE),
        exist_ok=True
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(content)

    print("[SUCCESS] Playlist Saved")


# ==========================================
# MAIN
# ==========================================

def main():

    print("==================================")
    print("LAL TV PLAYLIST GENERATOR")
    print("MADE BY: KALLYAN BISWAS")
    print("==================================")

    data = fetch_api()

    channels = find_channels(data)

    if not channels:
        raise RuntimeError("No channels found")

    online = process_channels(channels)

    print("[INFO] API Channels:", len(channels))
    print("[INFO] Online Channels:", len(online))

    if not online:
        raise RuntimeError("No online channels found")

    playlist = generate_playlist(online)

    save_playlist(playlist)

    print("==================================")
    print("PLAYLIST GENERATION COMPLETE")
    print("ONLINE CHANNELS:", len(online))
    print("==================================")


if __name__ == "__main__":
    main()
