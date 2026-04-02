"""
Media control handler — Spotify Web API + YouTube Data API.
Requires credentials in config.py.
"""


def handle(intent: dict) -> str:
    service = intent.get("service", "spotify").strip().lower()
    action = (intent.get("cmd") or intent.get("action", "")).strip().lower()
    query = intent.get("query", "").strip()
    value = intent.get("value")

    if service == "spotify":
        return _spotify(action, query, value)
    elif service == "youtube":
        return _youtube(action, query)
    else:
        return f"Media service '{service}' not supported."


def _spotify(action: str, query: str = "", value=None) -> str:
    try:
        from config import SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, SPOTIFY_REFRESH_TOKEN
    except ImportError:
        return "Spotify not configured. Add SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, SPOTIFY_REFRESH_TOKEN to config.py."

    token = _get_spotify_token(SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, SPOTIFY_REFRESH_TOKEN)
    if not token:
        return "Could not authenticate with Spotify."

    import requests
    headers = {"Authorization": f"Bearer {token}"}
    base = "https://api.spotify.com/v1/me/player"

    try:
        if action == "play":
            resp = requests.put(f"{base}/play", headers=headers, timeout=10)
            return "Spotify playing." if resp.status_code in (200, 204) else f"Spotify error: {resp.status_code}"

        elif action == "pause":
            resp = requests.put(f"{base}/pause", headers=headers, timeout=10)
            return "Spotify paused." if resp.status_code in (200, 204) else f"Spotify error: {resp.status_code}"

        elif action == "next":
            resp = requests.post(f"{base}/next", headers=headers, timeout=10)
            return "Skipped to next track." if resp.status_code in (200, 204) else f"Spotify error: {resp.status_code}"

        elif action == "previous":
            resp = requests.post(f"{base}/previous", headers=headers, timeout=10)
            return "Went to previous track." if resp.status_code in (200, 204) else f"Spotify error: {resp.status_code}"

        elif action == "volume" and value is not None:
            vol = max(0, min(100, int(value)))
            resp = requests.put(f"{base}/volume?volume_percent={vol}", headers=headers, timeout=10)
            return f"Spotify volume set to {vol}%." if resp.status_code in (200, 204) else f"Spotify error: {resp.status_code}"

        elif action == "search" or query:
            resp = requests.get(
                "https://api.spotify.com/v1/search",
                headers=headers,
                params={"q": query, "type": "track", "limit": 3},
                timeout=10,
            )
            if resp.status_code == 200:
                tracks = resp.json().get("tracks", {}).get("items", [])
                if not tracks:
                    return f"No Spotify results for '{query}'."
                lines = [f"Spotify results for '{query}':"]
                for t in tracks:
                    artist = t["artists"][0]["name"]
                    lines.append(f"  • {t['name']} — {artist}")
                return "\n".join(lines)
            return f"Spotify search error: {resp.status_code}"

        else:
            return f"Unknown Spotify action: '{action}'"

    except Exception as e:
        return f"Spotify error: {e}"


def _get_spotify_token(client_id: str, client_secret: str, refresh_token: str) -> str:
    import requests
    import base64

    credentials = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    try:
        resp = requests.post(
            "https://accounts.spotify.com/api/token",
            headers={"Authorization": f"Basic {credentials}"},
            data={"grant_type": "refresh_token", "refresh_token": refresh_token},
            timeout=10,
        )
        if resp.status_code == 200:
            return resp.json().get("access_token")
    except Exception:
        pass
    return ""


def _youtube(action: str, query: str = "") -> str:
    try:
        from config import YOUTUBE_API_KEY
    except ImportError:
        return "YouTube not configured. Add YOUTUBE_API_KEY to config.py."

    if not query:
        return "No search query provided."

    import requests

    try:
        resp = requests.get(
            "https://www.googleapis.com/youtube/v3/search",
            params={
                "q": query,
                "part": "snippet",
                "type": "video",
                "maxResults": 3,
                "key": YOUTUBE_API_KEY,
            },
            timeout=10,
        )
        if resp.status_code == 200:
            items = resp.json().get("items", [])
            if not items:
                return f"No YouTube results for '{query}'."
            lines = [f"YouTube results for '{query}':"]
            for item in items:
                title = item["snippet"]["title"]
                vid_id = item["id"]["videoId"]
                lines.append(f"  • {title}")
                lines.append(f"    https://youtube.com/watch?v={vid_id}")
            return "\n".join(lines)
        return f"YouTube API error: {resp.status_code}"
    except Exception as e:
        return f"YouTube error: {e}"
