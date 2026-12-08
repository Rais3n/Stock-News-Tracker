import pytest
import requests

from src.api_client import TIMEOUT_SECONDS, request_finnhub

FAKE_QUOTE = {
    "c": 189.5,
    "d": 1.2,
    "dp": 0.64,
    "h": 190.1,
    "l": 187.9,
    "o": 188.0,
    "pc": 188.3,
    "t": 1764950400,
}
URL_QUOTE = "https://finnhub.io/api/v1/quote"
FAKE_PARAMS = {
    "symbol": "AAPL",
    "from": "2026-10-10",
    "to": "2026-10-12",
}


class FakeResponse:
    def __init__(self, json_data, status_code=200):
        self.json_data = json_data
        self.status_code = status_code

    def json(self):
        return self.json_data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(response=self)


def test_success_returns_response_json(monkeypatch):
    def fake_get(url, **kwargs):
        return FakeResponse(FAKE_QUOTE)

    monkeypatch.setattr(requests, "get", fake_get)
    assert (
        request_finnhub(URL_QUOTE, api_key="APIKEY123", params=FAKE_PARAMS)
        == FAKE_QUOTE
    )


def test_timeout_raises_runtime_error(monkeypatch):
    def fake_get(url, **kwargs):
        raise requests.exceptions.Timeout

    monkeypatch.setattr(requests, "get", fake_get)
    with pytest.raises(RuntimeError, match=f"{TIMEOUT_SECONDS} seconds"):
        request_finnhub(URL_QUOTE, api_key="APIKEY123", params=FAKE_PARAMS)


def test_http_401_raises_runtime_error(monkeypatch):
    def fake_get(url, **kwargs):
        return FakeResponse(FAKE_QUOTE, 401)

    monkeypatch.setattr(requests, "get", fake_get)
    with pytest.raises(RuntimeError, match="401"):
        request_finnhub(URL_QUOTE, api_key="APIKEY123", params=FAKE_PARAMS)


def test_api_key_sent_in_header_not_params(monkeypatch):
    calls = []

    def fake_get(url, **kwargs):
        calls.append(kwargs)
        return FakeResponse(FAKE_QUOTE)

    monkeypatch.setattr(requests, "get", fake_get)
    api_key = "FAKEKEY123"
    request_finnhub(URL_QUOTE, api_key=api_key, params=FAKE_PARAMS)
    assert len(calls) == 1
    assert calls[0]["headers"] == {"X-Finnhub-Token": api_key}
    assert api_key not in calls[0]["params"].values()


def test_no_api_key_in_error_message(monkeypatch):
    api_key = "FAKEKEY123"

    def fake_get(url, **kwargs):
        raise requests.exceptions.RequestException(
            f"Connection failed: {URL_QUOTE}?token={api_key}"
        )

    monkeypatch.setattr(requests, "get", fake_get)
    with pytest.raises(RuntimeError) as exc_info:
        request_finnhub(URL_QUOTE, api_key=api_key, params=FAKE_PARAMS)
    assert api_key not in str(exc_info.value)
