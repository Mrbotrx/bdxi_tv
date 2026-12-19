import os
import re
import requests
from datetime import datetime, timezone
from urllib.parse import urljoin, urlencode, quote

# ==========================================
# LAL TV ADVANCED IPTV PLAYLIST GENERATOR
# MADE BY: KALLYAN BISWAS
# ==========================================

API_URL = "https://bdixbd.net/watch/list"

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
    "Accept": "application/json",
}


# ==========================================
# FETCH API
# ==========================================

def fetch_api():

    print("[INFO] Connecting to API...")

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
# FIND CHANNEL LIST
# ==========================================

def find_channels(data):

    if isinstance(data, list):

        if data and all(
            isinstance(x, dict) and "id" in x
            for x in data
        ):
            return data

        for item in data:

            result = find_channels(item)

            if result:
                return result

    elif isinstance(data, dict):

        channels = data.get("channels")

        if isinstance(channels, list):
            return channels

        for value in data.values():

            if isinstance(value, (dict, list)):

                result = find_channels(value)

                if result:
                    return result

    return []


# ==========================================
# FIND TOKEN
# ==========================================

def find_token(data):

    # GitHub repository variable/secret fallback
    token = os.getenv("PLAY_TOKEN", "").strip()

    if token:
        return token

    if isinstance(data, dict):

        token = data.get("token")

        if isinstance(token, str) and token.strip():
            return token.strip()

        for value in data.values():

            if isinstance(value, (dict, list)):

                result = find_token(value)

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

    value = re.sub(r"[\r\n\t]+", " ", value)

    return value


# ==========================================
# BUILD CHANNEL URL
# ==========================================

def build_stream_url(channel_id, token):

    channel_id = quote(str(channel_id), safe="")

    endpoint = f"{BASE_URL}/play/{channel_id}/web.m3u8"

    params = urlencode({
        "token": token
    })

    return f"{endpoint}?{params}"


# ==========================================
# BUILD LOGO URL
# ==========================================

def build_logo(path):

    if not path:
        return ""

    if path.startswith("http://") or path.startswith("https://"):
        return path

    return urljoin(BASE_URL + "/", path.lstrip("/"))


# ==========================================
# PROCESS CHANNELS
# ==========================================

def process_channels(channels, token):

    result = []

    seen = set()

    for channel in channels:

        if not isinstance(channel, dict):
            continue

        channel_id = clean_text(channel.get("id"))

        name = clean_text(channel.get("name"))

        group = clean_text(
            channel.get("group", "Others")
        )

        logo = build_logo(channel.get("logo"))

        online = channel.get("online")

        if not channel_id or not name:
            continue

        if online is not True:
            continue

        if channel_id in seen:
            continue

        seen.add(channel_id)

        stream_url = build_stream_url(
            channel_id,
            token
        )

        result.append({
            "id": channel_id,
            "name": name,
            "group": group or "Others",
            "logo": logo,
            "url": stream_url
        })

    return result


# ==========================================
# GENERATE M3U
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
        "",
    ]

    # Permanent IPTV LINKS channel

    lines.extend([
        f'#EXTINF:-1 tvg-id="" tvg-name="IPTV LINKS" '
        f'tvg-logo="{LOGO}" group-title="IPTV LINKS",IPTV LINKS',
        VIDEO,
        ""
    ])

    # API Channels

    for channel in channels:

        name = channel["name"]
        group = channel["group"]
        logo = channel["logo"]
        url = channel["url"]

        lines.append(
            f'#EXTINF:-1 tvg-id="{channel["id"]}" '
            f'tvg-name="{name}" '
            f'tvg-logo="{logo}" '
            f'group-title="{group}",{name}'
        )

        lines.append(url)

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

    print("[SUCCESS] Playlist Saved:", OUTPUT_FILE)


# ==========================================
# MAIN
# ==========================================

def main():

    try:

        data = fetch_api()

        channels = find_channels(data)

        print("[INFO] API Channels Found:", len(channels))

        if not channels:

            raise RuntimeError(
                "No channels found in API response. "
                "Check API JSON structure."
            )

        token = find_token(data)

        if not token:

            raise RuntimeError(
                "Playback token missing. "
                "Set PLAY_TOKEN after obtaining a valid token."
            )

        print("[SUCCESS] Playback token found")

        processed = process_channels(
            channels,
            token
        )

        print(
            "[INFO] Online Channels:",
            len(processed)
        )

        if not processed:

            raise RuntimeError(
                "No online channels found."
            )

        playlist = generate_playlist(processed)

        save_playlist(playlist)

        print("==================================")
        print("LAL TV PLAYLIST GENERATION SUCCESS")
        print("TOTAL CHANNELS:", len(processed) + 1)
        print("==================================")

    except Exception as error:

        print("[ERROR]", str(error))

        raise


if __name__ == "__main__":
    main()
