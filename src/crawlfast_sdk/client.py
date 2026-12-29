"""crawlfast's SDK: what crawlfast has of websites, and what it reads on the pages it saved. Plain HTTP over ``requests``.

    crawlfast = CrawlfastService(api_url="https://<your crawlfast>", api_key="cfk_…")
    crawlfast.look_up_websites(urls)            what crawlfast has of each address: {url: {"website_id", "pages_done", …}}
    crawlfast.website_status(url)               one address, with its homepage and crawl goals, or None
    crawlfast.read_pages(what, website_ids)     what is on each website's saved pages: emails, phones, logos or cms
    crawlfast.pulse()                           is the crawling moving: tasks that wait or run, nodes online

``api_key``: a connector key (X-API-Key), for the websites of that key's account. ``operator_secret``: sent with page
reads when given (X-Crawlfast-Internal-Secret). Reading pages crawls nothing and uses no AI.

Why an SDK with its own address and key: crawlfast can be installed anywhere, so the SDK knows no address of its own.
Does NOT save anything on the caller's side: it only asks.
"""
from __future__ import annotations

import requests

#: Seconds per call: looking up answers at once; reading pages reads files, so it may take a while
TIMEOUT = 30
READ_TIMEOUT = 300

#: What crawlfast reads from a website's saved pages, and the most websites per call
PAGE_READS = ("emails", "phones", "logos", "cms")
MOST_WEBSITES_PER_READ = 50
MOST_URLS_PER_LOOKUP = 2000


class CrawlfastServiceError(Exception):
    """crawlfast could not be asked, or refused the request. The message says why."""


class CrawlfastService:
    def __init__(self, api_url: str, api_key: str | None = None, operator_secret: str | None = None,
                 timeout: float = TIMEOUT):
        self.api_url = api_url.rstrip("/") + "/api/v1"
        self.api_key = api_key
        self.operator_secret = operator_secret
        self.timeout = timeout

    def _connector_headers(self) -> dict:
        if not self.api_key:
            raise CrawlfastServiceError("no crawlfast connector key")
        return {"X-API-Key": self.api_key}

    def _read_headers(self) -> dict:
        return {"X-Crawlfast-Internal-Secret": self.operator_secret} if self.operator_secret else {}

    def _ask(self, method: str, path: str, headers: dict, timeout: float | None = None, **request_options):
        """One call; the envelope's ``data``. None on a 404."""
        try:
            response = requests.request(method, f"{self.api_url}{path}", headers=headers,
                                        timeout=timeout or self.timeout, **request_options)
        except requests.RequestException as error:
            raise CrawlfastServiceError(f"{method} {path}: crawlfast did not answer: {error.__class__.__name__}") from error
        if response.status_code == 404:
            return None
        if response.status_code >= 400:
            raise CrawlfastServiceError(f"{method} {path}: HTTP {response.status_code}: {response.text[:300]}")
        answer = response.json() if response.content else {}
        return answer.get("data", answer) if isinstance(answer, dict) else answer

    def look_up_websites(self, urls: list[str]) -> dict:
        """What crawlfast has of each address, by its host, for the key's account; an address it does not have is
        left out. Up to MOST_URLS_PER_LOOKUP. Example: look_up_websites(["https://example.test/"]) ->
        {"https://example.test/": {"name": "example.test", "website_id": "…", "pages_done": 12, "homepage_done": True}}"""
        if len(urls) > MOST_URLS_PER_LOOKUP:
            raise CrawlfastServiceError(f"at most {MOST_URLS_PER_LOOKUP} addresses per lookup")
        if not urls:
            return {}
        found = self._ask("POST", "/connector/websites/lookup", self._connector_headers(), json={"urls": list(urls)})
        return (found or {}).get("websites") or {}

    def website_status(self, url: str) -> dict | None:
        """One address now: its pages (done, with problems, failed), its homepage and its crawl goals, or None when
        crawlfast has none. Example: {"website_id": "…", "pages_done": 12, "homepage": {"state": "done", …}, …}"""
        found = self._ask("GET", "/connector/websites/status", self._connector_headers(), params={"website": url})
        return (found or {}).get("found")

    def read_pages(self, what: str, website_ids: list[str]) -> dict:
        """What is on each website's saved pages, read by crawlfast's tool for ``what`` (one of PAGE_READS), up to
        MOST_WEBSITES_PER_READ. -> {website id: crawlfast's answer, or {"error": …}}. Examples of one answer:
        emails {"emails": [...], "pages_read": 12}; phones {"phones": [...]}; logos {"logos": [{"url", "score"}]};
        cms {"cms": "wordpress", "probability": 1.0}."""
        if what not in PAGE_READS:
            raise CrawlfastServiceError(f"what is one of {', '.join(PAGE_READS)}")
        if len(website_ids) > MOST_WEBSITES_PER_READ:
            raise CrawlfastServiceError(f"at most {MOST_WEBSITES_PER_READ} websites per read")
        if not website_ids:
            return {}
        answer = self._ask("POST", f"/parse/{what}/batch", self._read_headers(), timeout=READ_TIMEOUT,
                           json={"website_ids": [str(website_id) for website_id in website_ids]})
        return (answer or {}).get("websites") or {}

    def pulse(self) -> dict:
        """Is the crawling moving? {"tasks": {"pending", "running", "oldest_pending_age_s", …}, "nodes": {"total",
        "online", "list": [{"name", "online", "last_seen_age_s", …}]}, "checked_at"}."""
        return self._ask("GET", "/connector/fleet/health", self._connector_headers()) or {}
