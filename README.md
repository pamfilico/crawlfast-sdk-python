# crawlfast-sdk-python

Python SDK for crawlfast: ask what it has of a website, and read what is on the pages it saved (emails, phones, logos,
CMS, text), and have a website's sitemap and languages read. The SDK has no address of its own: you give it the address of the install you use.

## Install

```bash
poetry add "git+https://github.com/pamfilico/crawlfast-sdk-python.git#v0.4.0"
```

Python 3.10+, one dependency (`requests`).

## Quickstart

```python
from crawlfast_sdk import CrawlfastService

crawlfast = CrawlfastService(api_url="https://<your crawlfast>", api_key=settings.crawlfast_key)

found = crawlfast.look_up_websites(["https://example.test/"])
found["https://example.test/"]      # {"website_id": "…", "pages_done": 12, "homepage_done": True, …}

crawlfast.website_status("https://example.test/")       # one address, or None when crawlfast has none
```

## Keys

| Argument | Used by | Sent as |
|---|---|---|
| `api_key` | `look_up_websites`, `website_status`, the sitemap methods | `X-API-Key`: the websites of that key's account |
| `operator_secret` | `read_pages`, when given | `X-Crawlfast-Internal-Secret` |

Keep both in your settings, never in code.

## Methods

| Method | Answers | Most per call |
|---|---|---|
| `look_up_websites(urls)` | `{url: {"website_id", "pages_done", …}}`; an address crawlfast does not have is left out | 2000 addresses |
| `website_status(url)` | one address with its homepage and crawl goals, or `None` | 1 |
| `read_pages(what, website_ids)` | `{website id: answer, or {"error": …}}` | 50 websites |
| `queue_sitemap_read(url=… \| website_id=…)` | `{"id", "status": "pending"}`: a machine reads the sitemap and the languages; nothing is crawled | 1 |
| `sitemap_read(read_id, addresses=None)` | that read, or `None`; `"result"` once `"status"` is `"succeeded"` | 20,000 addresses |
| `website_sitemap(website_id, addresses=None, only_kept=False)` | what crawlfast keeps of it, or `None` when never read | 20,000 addresses |
| `pulse()` | is the crawling moving: `{"tasks": {…}, "nodes": {"online": 3, …}}` | |

`read_pages` reads saved pages only: it crawls nothing. `what` is one of `PAGE_READS`:

| `what` | One website's answer |
|---|---|
| `emails` | `{"emails": [...], "pages_read": 12}` |
| `phones` | `{"phones": [...]}` |
| `logos` | `{"logos": [{"url": "…", "score": …}]}` |
| `cms` | `{"cms": "wordpress", "probability": 1.0}` |
| `text` | `{"pages": [{"url", "title", "text", "words", "is_homepage", …}], "pages_read": 12, "pages_stored": 12}` |
| `metadata` | `{"pages": [{"url", "title", "description", "h1", "structured_types", …}]}` |
| `socials` | `{"profiles": [{"platform": "linkedin", "url", "handle", "kind", "on_pages"}], "pages_with_profile": 12}` |

`homepage_only=True` (phones, text, metadata, socials) reads only each homepage. `one_language=True` (text, metadata) gives one address per page, the
English one when there is one, and adds `locales` and `locale_kept`.

A sitemap's `result`: `{"url", "found", "count": 723, "kept_count": 120, "locales": ["de", "en"], "locale_count": 2,
"locale_kept": "en", "files", "problem", "cut_short", "addresses": [{"url", "lastmod", "locale", "kept"}]}`. `kept`: the
address a one-language crawl reads; of a page in several languages the others are `false`. `problem` says why nothing was
found when the website refused (`"http 403"`).

## Errors

Every failure is a `CrawlfastServiceError` whose message says why: no key given, crawlfast did not answer, an HTTP
error with its status, or too many items in one call.

## Versions

Releases are tags (`vX.Y.Z`); see [CHANGELOG.md](CHANGELOG.md). Pin one in your install line.

## Develop

```bash
make test        # no network: requests is replaced by a fake service
```
