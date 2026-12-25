import asyncio
import ipaddress
import socket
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
    url = url.strip()
    if "://" not in url:
        url = "https://" + url
    return url


async def resolve_public_url(url: str):
    try:
        parsed = httpx.URL(normalize_url(url))
        if (parsed.scheme not in ("http", "https") or not parsed.host
                or parsed.username or parsed.password or parsed.port not in (None, 80, 443)):
            raise ValueError("Only public HTTP(S) websites on standard ports are supported.")
        host = parsed.raw_host.decode("ascii")
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        addresses = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
        ips = [ipaddress.ip_address(a[4][0]) for a in addresses]
        if not ips or any(not ip.is_global or ip.is_multicast for ip in ips):
            raise ValueError("Private or non-public network destinations are blocked.")
        return parsed, str(ips[0])
    except (socket.gaierror, httpx.InvalidURL, UnicodeError) as exc:
        raise ValueError("Invalid or unresolvable website address.") from exc


async def extract_url_text(url: str, timeout: float = 15.0) -> str:
    """Resolve every hop, connect to the validated IP, preserve Host and TLS SNI."""
    try:
        async with asyncio.timeout(timeout):
            for _ in range(5):
                parsed, address = await resolve_public_url(url)
                pinned = parsed.copy_with(host=address)
                # New client for every hop: do not reuse connections for different TLS names.
                async with httpx.AsyncClient(timeout=timeout, trust_env=False,
                                              follow_redirects=False) as client:
                    async with client.stream("GET", pinned, headers={
                        "Host": parsed.netloc.decode("ascii"),
                        "User-Agent": "AskFlow/1.0", "Accept": "text/html,text/plain",
                    }, extensions={"sni_hostname": parsed.raw_host.decode("ascii")}) as response:
                        if response.is_redirect:
                            location = response.headers.get("location")
                            if not location:
                                raise ValueError("Invalid website redirect.")
                            url = str(parsed.join(location))
                            continue
                        response.raise_for_status()
                        content_type = response.headers.get("content-type", "").lower()
                        if not any(t in content_type for t in ("text/html", "text/plain", "application/xhtml+xml")):
                            raise ValueError("Website must return readable HTML or plain text.")
                        body = bytearray()
                        async for chunk in response.aiter_bytes(chunk_size=65536):
                            body.extend(chunk)
                            if len(body) > 2 * 1024 * 1024:
                                raise ValueError("Webpage exceeds 2 MiB.")
                        stripper = HTMLStripper()
                        decoded = body.decode(response.encoding or "utf-8", errors="replace")
                        if "text/plain" in content_type:
                            text = decoded
                        else:
                            stripper.feed(decoded)
                            text = stripper.get_data()
                        if len(text.strip()) < 15:
                            raise ValueError("No readable webpage text.")
                        return text.strip()
            raise ValueError("Too many website redirects.")
    except (TimeoutError, httpx.HTTPError) as exc:
        raise ValueError("Website could not be fetched.") from exc
