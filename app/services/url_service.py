from html.parser import HTMLParser
from typing import Set
import httpx

# Only non-void container tags with corresponding </tag> closing tags should be ignored
IGNORE_TAGS: Set[str] = {
    "script",
    "style",
    "head",
    "title",
    "noscript",
    "svg",
    "iframe",
}


class HTMLStripper(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fed = []
        self.ignore_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() in IGNORE_TAGS:
            self.ignore_depth += 1

    def handle_endtag(self, tag):
        if tag.lower() in IGNORE_TAGS and self.ignore_depth > 0:
            self.ignore_depth -= 1

    def handle_data(self, data):
        if self.ignore_depth == 0:
            text = data.strip()
            if text:
                self.fed.append(text)

    def get_data(self) -> str:
        return "\n".join(self.fed)


def normalize_url(url: str) -> str:
    """Ensure URL has a valid scheme."""
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


async def extract_url_text(url: str, timeout: float = 15.0) -> str:
    """Fetch webpage HTML with browser-like headers and extract visible body text.

    Raises:
        ValueError: with a clear, user-facing error message if fetching fails.
    """
    clean_url = normalize_url(url)

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
    }

    try:
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=timeout,
            verify=True,
        ) as client:
            resp = await client.get(clean_url, headers=headers)
            resp.raise_for_status()
            html_content = resp.text
    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code
        phrase = exc.response.reason_phrase
        if status_code == 403:
            raise ValueError(
                f"Access denied (HTTP 403 Forbidden) by {clean_url}. The site may block automated scrapers or require login."
            ) from exc
        elif status_code == 404:
            raise ValueError(f"Page not found (HTTP 404) at {clean_url}.") from exc
        elif status_code >= 500:
            raise ValueError(f"Remote website server error (HTTP {status_code} {phrase}) at {clean_url}.") from exc
        else:
            raise ValueError(f"Webpage returned HTTP status {status_code} ({phrase}).") from exc
    except httpx.TimeoutException as exc:
        raise ValueError(
            f"Connection to '{clean_url}' timed out after {timeout:.0f} seconds. The website may be slow or offline."
        ) from exc
    except httpx.ConnectError as exc:
        raise ValueError(
            f"Could not connect to '{clean_url}'. Please check if the domain is correct and active."
        ) from exc
    except httpx.RequestError as exc:
        raise ValueError(f"Failed to fetch webpage '{clean_url}': {str(exc)}") from exc

    stripper = HTMLStripper()
    try:
        stripper.feed(html_content)
    except Exception as exc:
        raise ValueError(f"Failed to parse HTML from '{clean_url}': {str(exc)}") from exc

    text = stripper.get_data().strip()

    if not text or len(text) < 15:
        raise ValueError(
            f"No readable text could be extracted from '{clean_url}'. "
            "The site may be a client-side Single Page Application (SPA requiring JavaScript) or protected by a bot challenge."
        )

    return text
