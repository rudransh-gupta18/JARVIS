"""
services/web_search.py — Live Web Search and Knowledge Lookup for Jarvis
"""

import requests
import urllib.parse
import webbrowser

def search_web(query: str) -> str:
    """
    Searches DuckDuckGo Instant Answer API and Wikipedia for factual summaries.
    Returns a spoken summary.
    """
    clean_query = query.strip()
    encoded = urllib.parse.quote_plus(clean_query)

    # 1. Try DuckDuckGo Instant Answer API
    try:
        ddg_url = f"https://api.duckduckgo.com/?q={encoded}&format=json&no_html=1&skip_disambig=1"
        res = requests.get(ddg_url, timeout=6)
        if res.status_code == 200:
            data = res.json()
            abstract = data.get("AbstractText", "").strip()
            if abstract:
                return f"According to online sources, {abstract}"
    except Exception:
        pass

    # 2. Try Wikipedia Summary API
    try:
        wiki_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
        res = requests.get(wiki_url, timeout=6)
        if res.status_code == 200:
            data = res.json()
            extract = data.get("extract", "").strip()
            if extract:
                # Return first 2 sentences
                sentences = extract.split(". ")
                summary = ". ".join(sentences[:2])
                return f"Here is what I found: {summary}."
    except Exception:
        pass

    # 3. Fallback: Open browser search
    webbrowser.open(f"https://www.google.com/search?q={encoded}")
    return f"I opened Google search results for {clean_query} in your browser, Sir."


def search_youtube(query: str) -> str:
    """Opens YouTube search results in default browser."""
    encoded = urllib.parse.quote_plus(query.strip())
    url = f"https://www.youtube.com/results?search_query={encoded}"
    webbrowser.open(url)
    return f"Searching YouTube for {query}, Sir."
