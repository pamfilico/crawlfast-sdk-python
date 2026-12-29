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


def test_read_pages_refuses_an_unknown_what(sent):
    with pytest.raises(CrawlfastServiceError):
        CrawlfastService("https://crawlfast.example.test").read_pages("menus", ["w-1"])
    assert sent == []


def test_pulse_asks_for_the_fleets_health_with_the_connector_key(sent):
    CrawlfastService("https://crawlfast.example.test", api_key="cfk_test").pulse()
    assert (sent[0]["method"], sent[0]["url"]) == ("GET", "https://crawlfast.example.test/api/v1/connector/fleet/health")
    assert sent[0]["headers"] == {"X-API-Key": "cfk_test"}
