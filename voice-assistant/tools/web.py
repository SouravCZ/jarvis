"""Open a web search in the user's default browser."""

import urllib.parse
import webbrowser


def web_search(query: str) -> str:
    """Open a Google web search in the default browser.

    Args:
        query: The search terms to look up.
    """
    clean_query = query.strip()
    if not clean_query:
        return "Please provide something to search for."

    url = "https://www.google.com/search?q=" + urllib.parse.quote_plus(clean_query)
    opened = webbrowser.open(url)
    if not opened:
        return f"Could not open the browser for '{clean_query}'."
    return f"Opened a web search for '{clean_query}' in your browser."
