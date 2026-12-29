"""crawlfast's SDK: what crawlfast has of websites, and what it reads on the pages it saved. Plain HTTP over ``requests``.

    crawlfast = CrawlfastService(api_url="https://<your crawlfast>", api_key="cfk_…")
    crawlfast.look_up_websites(urls)            what crawlfast has of each address: {url: {"website_id", "pages_done", …}}
    crawlfast.website_status(url)               one address, with its homepage and crawl goals, or None
    crawlfast.read_pages(what, website_ids)     what is on each website's saved pages: emails, phones, logos, cms, text
    crawlfast.queue_sitemap_read(url=…)         a machine reads the website's sitemap and languages: {"id", "status"}
    crawlfast.sitemap_read(read_id)             that read, with what it found once "status" is "succeeded"
    crawlfast.website_sitemap(website_id)       the sitemap and languages crawlfast keeps of a website, or None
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
PAGE_READS = ("emails", "phones", "logos", "cms", "text", "metadata", "socials")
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

    def read_pages(self, what: str, website_ids: list[str], homepage_only: bool = False, one_language: bool = False) -> dict:
        """What is on each website's saved pages, read by crawlfast's tool for ``what`` (one of PAGE_READS), up to
        MOST_WEBSITES_PER_READ. -> {website id: crawlfast's answer, or {"error": …}}. Examples of one answer:
        emails {"emails": [...], "pages_read": 12}; phones {"phones": [...]}; logos {"logos": [{"url", "score"}]};
        cms {"cms": "wordpress", "probability": 1.0}; text {"pages": [{"url", "title", "text", "words", "page_number",
        "page_id", "is_homepage"}], "pages_read": 12, "pages_stored": 12}; metadata {"pages": [{"url", "title",
        "description", "h1", "canonical", "structured_types", …}]};
        socials {"profiles": [{"platform": "linkedin", "url", "handle", "kind", "on_pages"}]}. ``homepage_only``: only each homepage (phones,
        text, metadata, socials). ``one_language`` (text, metadata): one address per page, English when there is one; the answer then also has
        "locales" and "locale_kept"."""
        if what not in PAGE_READS:
            raise CrawlfastServiceError(f"what is one of {', '.join(PAGE_READS)}")
        if len(website_ids) > MOST_WEBSITES_PER_READ:
            raise CrawlfastServiceError(f"at most {MOST_WEBSITES_PER_READ} websites per read")
        if not website_ids:
            return {}
        answer = self._ask("POST", f"/parse/{what}/batch", self._read_headers(), timeout=READ_TIMEOUT,
                           json={"website_ids": [str(website_id) for website_id in website_ids],
                                 **({"homepage_only": True} if homepage_only else {}),
                                 **({"one_language": True} if one_language else {})})
        return (answer or {}).get("websites") or {}

    def queue_sitemap_read(self, url: str | None = None, website_id: str | None = None, address: str | None = None,
                           external_ref: str | None = None) -> dict:
        """Ask for a website's sitemap and languages: one of crawlfast's machines reads robots.txt, the sitemaps and the
        homepage; nothing is crawled or saved as a page. ``address`` "residential": only a home machine reads it.
        Example: queue_sitemap_read(url="https://example.test") -> {"id": "…", "status": "pending", "website_id": None}"""
        if not url and not website_id:
            raise CrawlfastServiceError("a url or a website_id is needed")
        given = {"url": url, "website_id": website_id, "address": address, "external_ref": external_ref}
        queued = self._ask("POST", "/connector/sitemap-reads", self._connector_headers(),
                           json={name: value for name, value in given.items() if value})
        if queued is None:
            raise CrawlfastServiceError("crawlfast has no such website, or cannot read sitemaps yet")
        return queued

    def sitemap_read(self, read_id: str, addresses: int | None = None) -> dict | None:
        """A queued read as it is now, or None (never queued). "status": pending, claimed, running, succeeded, failed.
        Its "result": {"url", "found", "count", "kept_count", "locales": ["de", "en"], "locale_count", "locale_kept": "en",
        "files", "problem", "cut_short", "addresses": [{"url", "lastmod", "locale", "kept"}]}. ``addresses``: how many to
        list (2000 when left out, at most 20,000), the kept ones first."""
        return self._ask("GET", f"/connector/sitemap-reads/{read_id}", self._connector_headers(),
                         params={"addresses": addresses} if addresses is not None else None)

    def website_sitemap(self, website_id: str, addresses: int | None = None, only_kept: bool = False) -> dict | None:
        """What crawlfast keeps of a website's sitemap and languages, or None when it never read them: the fields of
        ``sitemap_read``'s result and "read_at". ``addresses=0``: the numbers only."""
        params = {**({"addresses": addresses} if addresses is not None else {}), **({"kept": 1} if only_kept else {})}
        return self._ask("GET", f"/connector/websites/id/{website_id}/sitemap", self._connector_headers(),
                         params=params or None)

    def pulse(self) -> dict:
        """Is the crawling moving? {"tasks": {"pending", "running", "oldest_pending_age_s", …}, "nodes": {"total",
        "online", "list": [{"name", "online", "last_seen_age_s", …}]}, "checked_at"}."""
        return self._ask("GET", "/connector/fleet/health", self._connector_headers()) or {}
