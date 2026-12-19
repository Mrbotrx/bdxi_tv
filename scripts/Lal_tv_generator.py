import os
import re
import time
import requests

from datetime import datetime, timezone
from urllib.parse import urljoin, quote, urlencode
from concurrent.futures import ThreadPoolExecutor, as_completed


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


# ==========================================
# NORMAL FAST SETTINGS
# ==========================================

MAX_RESPONSE_TIME = 10.0

CONNECT_TIMEOUT = 7
READ_TIMEOUT = 12

MAX_WORKERS = 15

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/vnd.apple.mpegurl, "
              "application/x-mpegURL, */*"
}


# ==========================================
# FETCH API
# ==========================================

def fetch_api():

    if not API_URL:
        raise RuntimeError("LAL_TV_API_URL Secret Missing")

    print("[INFO] Connecting API...")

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
            isinstance(item, dict) and "id" in item
            for item in data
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

    path = str(path).strip()

    if path.startswith(("http://", "https://")):
        return path

    return urljoin(
        BASE_URL + "/",
        path.lstrip("/")
    )


# ==========================================
# PLAYBACK URL
# ==========================================

def build_stream_url(channel_id, token):

    channel_id = quote(str(channel_id), safe="")

    endpoint = (
        f"{BASE_URL}/play/{channel_id}/web.m3u8"
    )

    return endpoint + "?" + urlencode({
        "token": token
    })


# ==========================================
# ONLINE CHECK
# ==========================================

def is_online(channel):

    value = channel.get("online")

    return (
        value is True
        or str(value).lower() == "true"
    )


# ==========================================
# CHECK WORKING + NORMAL FAST
# ==========================================

def check_stream(channel):

    url = channel["url"]

    start_time = time.perf_counter()

    try:

        with requests.get(
            url,
            headers=HEADERS,
            timeout=(
                CONNECT_TIMEOUT,
                READ_TIMEOUT
            ),
            stream=True,
            allow_redirects=True
        ) as response:

            elapsed = time.perf_counter() - start_time

            if response.status_code not in (200, 206):

                print(
                    f"[FAILED] {channel['name']} "
                    f"| HTTP {response.status_code}"
                )

                return None

            content = response.raw.read(8192)

            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()

        if not content:
            return None

        text = content.decode(
            "utf-8",
            errors="ignore"
        ).lstrip("\ufeff \r\n\t")

        is_m3u8 = (
            text.startswith("#EXTM3U")
            or "mpegurl" in content_type
        )

        if not is_m3u8:

            print(
                f"[INVALID] {channel['name']}"
            )

            return None

        # Normal fast filter
        if elapsed > MAX_RESPONSE_TIME:

            print(
                f"[SLOW] {channel['name']} "
                f"| {elapsed:.2f}s"
            )

            return None

        channel["response_time"] = elapsed

        print(
            f"[WORKING] {channel['name']} "
            f"| {elapsed:.2f}s"
        )

        return channel

    except requests.RequestException as error:

        print(
            f"[FAILED] {channel['name']} "
            f"| {str(error)[:100]}"
        )

        return None

    except Exception as error:

        print(
            f"[ERROR] {channel['name']} "
            f"| {str(error)[:100]}"
        )

        return None


# ==========================================
# PROCESS CHANNELS
# ==========================================

def process_channels(channels, token):

    result = []

    seen = set()

    for channel in channels:

        if not isinstance(channel, dict):
            continue

        if not is_online(channel):
            continue

        channel_id = clean_text(
            channel.get("id")
        )

        name = clean_text(
            channel.get("name")
        )

        if not channel_id or not name:
            continue

        if channel_id in seen:
            continue

        seen.add(channel_id)

        group = clean_text(
            channel.get("group") or "Others"
        )

        logo = build_logo(
            channel.get("logo")
        )

        stream_url = build_stream_url(
            channel_id,
            token
        )

        result.append({

            "id": channel_id,
            "name": name,
            "group": group,
            "logo": logo,
            "url": stream_url

        })

    print("[INFO] API CHANNELS:", len(channels))
    print("[INFO] ONLINE CHANNELS:", len(result))

    return result


# ==========================================
# WORKING + FAST FILTER
# ==========================================

def filter_fast_channels(channels):

    print()
    print("===================================")
    print("WORKING + NORMAL FAST SCANNER")
    print("===================================")

    working_channels = []

    total = len(channels)

    with ThreadPoolExecutor(
        max_workers=MAX_WORKERS
    ) as executor:

        futures = [
            executor.submit(check_stream, channel)
            for channel in channels
        ]

        for index, future in enumerate(
            as_completed(futures), 1
        ):

            result = future.result()

            if result:
                working_channels.append(result)

            print(
                f"[PROGRESS] {index}/{total} "
                f"| Working: {len(working_channels)}"
            )

    # Fastest first, without requiring super-fast speed.
    working_channels.sort(
        key=lambda x: x["response_time"]
    )

    print()
    print("[SUCCESS] WORKING CHANNELS:",
          len(working_channels))

    return working_channels


# ==========================================
# GENERATE M3U PLAYLIST
# ==========================================

def generate_playlist(channels):

    now = datetime.now(timezone.utc)

    total_channels = len(channels) + 1

    lines = [

        "#EXTM3U",
        "#EXTENC:UTF-8",

        "# ==================================",
        "# LAL TV ADVANCED IPTV PLAYLIST",
        "# MADE BY: KALLYAN BISWAS",
        "# ==================================",

        f"#TOTAL CHANNELS: {total_channels}",

        f"#LAST UPDATE: {now.strftime('%Y-%m-%d %H:%M UTC')}",

        f"#FACEBOOK: {FACEBOOK}",
        f"#TELEGRAM: {TELEGRAM}",
        f"#TELEGRAM GROUP: {TELEGRAM_GROUP}",

        "#STATUS: AUTO UPDATED",
        "#SOURCE: PRIVATE",

        "#FILTER: WORKING + NORMAL FAST ONLY",

        f"#MAX RESPONSE TIME: {MAX_RESPONSE_TIME}s",

        "#SORT: FASTEST FIRST",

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

    # API CHANNELS

    for channel in channels:

        lines.append(

            f'#EXTINF:-1 '
            f'tvg-id="{channel["id"]}" '
            f'tvg-name="{channel["name"]}" '
            f'tvg-logo="{channel["logo"]}" '
            f'group-title="{channel["group"]}",'
            f'{channel["name"]}'

        )

        lines.append(channel["url"])

        lines.append("")

    return "\n".join(lines)


# ==========================================
# SAVE PLAYLIST
# ==========================================

def save_playlist(content):

    directory = os.path.dirname(OUTPUT_FILE)

    os.makedirs(directory, exist_ok=True)

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8",
        newline="\n"
    ) as file:

        file.write(content)

    print("[SUCCESS] Playlist Saved:", OUTPUT_FILE)


# ==========================================
# MAIN
# ==========================================

def main():

    print("===================================")
    print("LAL TV ADVANCED PLAYLIST GENERATOR")
    print("MADE BY: KALLYAN BISWAS")
    print("===================================")

    data = fetch_api()

    channels = find_channels(data)

    if not channels:
        raise RuntimeError("No API channels found")

    token = find_token(data)

    if not token:
        raise RuntimeError("Playback token missing")

    online_channels = process_channels(
        channels,
        token
    )

    if not online_channels:
        raise RuntimeError("No online channels found")

    fast_channels = filter_fast_channels(
        online_channels
    )

    if not fast_channels:
        raise RuntimeError(
            "No working channels found. "
            "Previous playlist preserved."
        )

    playlist = generate_playlist(
        fast_channels
    )

    save_playlist(playlist)

    print()
    print("===================================")
    print("PLAYLIST GENERATION SUCCESS")
    print("===================================")

    print("API CHANNELS:", len(channels))
    print("ONLINE CHANNELS:", len(online_channels))
    print("WORKING + FAST:", len(fast_channels))
    print("TOTAL CHANNELS:", len(fast_channels) + 1)

    print(
        "FASTEST RESPONSE:",
        f"{fast_channels[0]['response_time']:.2f}s"
    )

    print("OUTPUT:", OUTPUT_FILE)

    print("===================================")


if __name__ == "__main__":
    main()
