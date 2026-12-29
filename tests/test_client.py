"""What each method SENDS: method, URL, headers and body. requests is replaced, nothing leaves the machine."""
from __future__ import annotations

import pytest

from crawlfast_sdk import CrawlfastService, CrawlfastServiceError
from crawlfast_sdk import client as client_module


class FakeResponse:
    def __init__(self, status_code=200, body=None):
        self.status_code = status_code
        self._body = body if body is not None else {"data": {}}
        self.content = b"{}"
        self.text = ""

    def json(self):
        return self._body


@pytest.fixture
def sent(monkeypatch):
    calls = []

    def fake_request(method, url, headers=None, timeout=None, **options):
        calls.append({"method": method, "url": url, "headers": headers, **options})
        return FakeResponse(body={"data": {"websites": {"https://example.test/": {"website_id": "w-1"}}, "found": None}})

    monkeypatch.setattr(client_module.requests, "request", fake_request)
    return calls


def test_look_up_websites_posts_the_addresses_with_the_connector_key(sent):
    crawlfast = CrawlfastService("https://crawlfast.example.test", api_key="cfk_test")
    found = crawlfast.look_up_websites(["https://example.test/"])
    assert found == {"https://example.test/": {"website_id": "w-1"}}
    assert sent[0]["method"] == "POST"
    assert sent[0]["url"] == "https://crawlfast.example.test/api/v1/connector/websites/lookup"
    assert sent[0]["headers"] == {"X-API-Key": "cfk_test"}
    assert sent[0]["json"] == {"urls": ["https://example.test/"]}


def test_read_pages_posts_the_website_ids_to_the_tool_of_what(sent):
    crawlfast = CrawlfastService("https://crawlfast.example.test", operator_secret="secret-test")
    crawlfast.read_pages("logos", ["w-1"])
    assert sent[0]["url"] == "https://crawlfast.example.test/api/v1/parse/logos/batch"
    assert sent[0]["headers"] == {"X-Crawlfast-Internal-Secret": "secret-test"}
    assert sent[0]["json"] == {"website_ids": ["w-1"]}


def test_only_the_homepages_words_are_asked_for_when_told(sent):
    CrawlfastService("https://crawlfast.example.test").read_pages("text", ["w-1"], homepage_only=True)
    assert sent[0]["url"].endswith("/parse/text/batch")
    assert sent[0]["json"] == {"website_ids": ["w-1"], "homepage_only": True}


def test_read_pages_refuses_an_unknown_what(sent):
    with pytest.raises(CrawlfastServiceError):
        CrawlfastService("https://crawlfast.example.test").read_pages("menus", ["w-1"])
    assert sent == []


def test_pulse_asks_for_the_fleets_health_with_the_connector_key(sent):
    CrawlfastService("https://crawlfast.example.test", api_key="cfk_test").pulse()
    assert (sent[0]["method"], sent[0]["url"]) == ("GET", "https://crawlfast.example.test/api/v1/connector/fleet/health")
    assert sent[0]["headers"] == {"X-API-Key": "cfk_test"}


def test_one_language_is_asked_for_when_told(sent):
    CrawlfastService("https://crawlfast.example.test").read_pages("text", ["w-1"], one_language=True)
    assert sent[0]["json"] == {"website_ids": ["w-1"], "one_language": True}


def test_a_sitemap_read_is_queued_and_asked_about(sent):
    crawlfast = CrawlfastService("https://crawlfast.example.test", api_key="cfk_1")
    crawlfast.queue_sitemap_read(url="https://example.test", external_ref="work-1")
    crawlfast.sitemap_read("read-1", addresses=50)
    crawlfast.website_sitemap("w-1", addresses=0)
    crawlfast.website_sitemap("w-1", only_kept=True)
    assert [(one["method"], one["url"].split("/api/v1")[1]) for one in sent] == [
        ("POST", "/connector/sitemap-reads"), ("GET", "/connector/sitemap-reads/read-1"),
        ("GET", "/connector/websites/id/w-1/sitemap"), ("GET", "/connector/websites/id/w-1/sitemap")]
    assert sent[0]["json"] == {"url": "https://example.test", "external_ref": "work-1"}
    assert [one.get("params") for one in sent[1:]] == [{"addresses": 50}, {"addresses": 0}, {"kept": 1}]


def test_a_sitemap_read_needs_a_website(sent):
    with pytest.raises(CrawlfastServiceError):
        CrawlfastService("https://crawlfast.example.test", api_key="cfk_1").queue_sitemap_read()
    assert sent == []
