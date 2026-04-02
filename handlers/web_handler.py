import requests


DDGO_API = "https://api.duckduckgo.com/"


def search(intent: dict) -> str:
    query = intent.get("query", "").strip()
    if not query:
        return "No search query provided."

    try:
        resp = requests.get(
            DDGO_API,
            params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        return f"Web search failed: {e}"

    lines = [f"Search results for '{query}':"]

    # Abstract (direct answer)
    if data.get("Abstract"):
        lines.append(f"\n  {data['AbstractText']}")
        if data.get("AbstractURL"):
            lines.append(f"  Source: {data['AbstractURL']}")

    # Related topics
    topics = data.get("RelatedTopics", [])[:5]
    if topics:
        lines.append("\n  Related:")
        for t in topics:
            if isinstance(t, dict) and t.get("Text"):
                url = t.get("FirstURL", "")
                lines.append(f"  • {t['Text'][:120]}")
                if url:
                    lines.append(f"    {url}")

    if len(lines) == 1:
        lines.append(f"  No instant results found. Try: https://duckduckgo.com/?q={query.replace(' ', '+')}")

    return "\n".join(lines)
