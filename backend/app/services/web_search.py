import json
import re
import urllib.error
import urllib.request
from ..core.config import get_settings

_SEARCH_PATTERNS = re.compile(
    r"\b("
    r"latest|recent|recently|today|tonight|yesterday|this week|this month|this year|"
    r"current|currently|right now|up[- ]to[- ]date|breaking|news|headlines|"
    r"weather|forecast|stock price|price of|exchange rate|live score|score of|"
    r"who won|who is the current|released|release date|new version|update on|"
    r"2025|2026|2027"
    r")\b",
    re.IGNORECASE,
)


def needs_web_search(question: str) -> bool:
    return bool(_SEARCH_PATTERNS.search(question or ""))


def search_web(query: str, max_results: int = 5) -> list[dict]:
    s = get_settings()
    api_key = (s.tavily_api_key or "").strip()
    if not api_key:
        raise RuntimeError(
            "Web search is not configured. Add TAVILY_API_KEY to .env and restart the backend."
        )
    payload = json.dumps({
        "api_key": api_key,
        "query": query.strip(),
        "max_results": max_results,
        "search_depth": "basic",
        "include_answer": False,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.tavily.com/search",
        data=payload,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise RuntimeError("Tavily API authentication failed. Verify TAVILY_API_KEY in .env.") from exc
        raise RuntimeError(f"Web search failed (HTTP {exc.code}).") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError("Unable to reach the web search service. Check network connectivity.") from exc

    results = []
    for item in data.get("results", []):
        url = (item.get("url") or "").strip()
        if not url:
            continue
        results.append({
            "title": (item.get("title") or url).strip(),
            "url": url,
            "content": (item.get("content") or "").strip(),
        })
    return results
