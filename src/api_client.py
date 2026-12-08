from typing import Any

import requests

TIMEOUT_SECONDS = 5


def request_finnhub(url: str, api_key: str, params: dict) -> Any:
    try:
        data = requests.get(
            url,
            timeout=TIMEOUT_SECONDS,
            params=params,
            headers={"X-Finnhub-Token": api_key},
        )
        data.raise_for_status()
        return data.json()
    except requests.exceptions.Timeout as e:
        raise RuntimeError(
            f"Finnhub did not respond within {TIMEOUT_SECONDS} seconds ({url})"
        ) from e
    except requests.exceptions.HTTPError as e:
        raise RuntimeError(
            f"Finnhub returned HTTP {e.response.status_code} ({url})"
        ) from e
    except requests.exceptions.JSONDecodeError as e:
        raise RuntimeError(f"Finnhub returned invalid JSON ({url})") from e
    except requests.exceptions.RequestException as e:
        raise RuntimeError(
            f"Could not connect to Finnhub ({type(e).__name__}, {url})"
        ) from e


def get_company_news(
    ticker: str, date_from: str, date_to: str, api_key: str
) -> list[dict]:
    params = {
        "symbol": ticker,
        "from": date_from,
        "to": date_to,
    }
    url = "https://finnhub.io/api/v1/company-news"
    return request_finnhub(url, api_key, params)


def fetch_quote(ticker: str, api_key: str) -> dict:
    url = "https://finnhub.io/api/v1/quote"
    params = {"symbol": ticker}
    return request_finnhub(url, api_key, params)
