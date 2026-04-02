import subprocess
import requests

DDGO_API = "https://api.duckduckgo.com/"


def _open_in_browser(url: str) -> None:
    """Open a URL in Firefox via swaymsg (non-blocking)."""
    subprocess.Popen(
        ["swaymsg", "exec", f"firefox '{url}'"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def search(intent: dict) -> str:
    query = intent.get("query", "").strip()
    if not query:
        return "No search query provided."

    search_url = "https://duckduckgo.com/?q=" + query.replace(" ", "+")

    try:
        resp = requests.get(
            DDGO_API,
            params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        _open_in_browser(search_url)
        return f"Search request failed ({e}). Opening browser."

    lines = [f"Search results for '{query}':"]

    # Abstract (direct answer)
    if data.get("AbstractText"):
        lines.append(f"\n  {data['AbstractText']}")
        if data.get("AbstractURL"):
            lines.append(f"  Source: {data['AbstractURL']}")

    # Related topics
    topics = data.get("RelatedTopics", [])[:5]
    if topics:
        lines.append("\n  Related:")
        for t in topics:
            if isinstance(t, dict) and t.get("Text"):
                lines.append(f"  • {t['Text'][:120]}")
                if t.get("FirstURL"):
                    lines.append(f"    {t['FirstURL']}")

    # No instant answer — open browser
    if len(lines) == 1:
        _open_in_browser(search_url)
        return f"No instant answer for '{query}'. Opening browser."

    return "\n".join(lines)
