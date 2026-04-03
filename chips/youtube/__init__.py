NAME         = "youtube"
FOCUSABLE    = False
CAPABILITIES = ["youtube_search"]
EXAMPLES = [
    '"search youtube for lo fi beats" → {"action": "youtube_search", "query": "lo fi beats"}',
    '"find on youtube: dark side of the moon" → {"action": "youtube_search", "query": "dark side of the moon"}',
    '"youtube synthwave playlist" → {"action": "youtube_search", "query": "synthwave playlist"}',
]


def handle(intent: dict) -> str:
    query = intent.get("query", "").strip()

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
                "q":          query,
                "part":       "snippet",
                "type":       "video",
                "maxResults": 3,
                "key":        YOUTUBE_API_KEY,
            },
            timeout=10,
        )
        if resp.status_code == 200:
            items = resp.json().get("items", [])
            if not items:
                return f"No YouTube results for '{query}'."
            lines = [f"YouTube results for '{query}':"]
            for item in items:
                title  = item["snippet"]["title"]
                vid_id = item["id"]["videoId"]
                lines.append(f"  • {title}")
                lines.append(f"    https://youtube.com/watch?v={vid_id}")
            return "\n".join(lines)
        return f"YouTube API error: {resp.status_code}"
    except Exception as e:
        return f"YouTube error: {e}"
