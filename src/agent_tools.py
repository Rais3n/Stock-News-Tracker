from datetime import UTC, datetime

from rag.qdrant_store import QdrantStore
from src.api_client import fetch_quote
from src.cache import ensure_fresh_news


def search_news(
    qdrant: QdrantStore, finnhub_key: str, ticker: str, query: str
) -> list[dict]:
    ticker = ticker.strip().upper()
    ensure_fresh_news(qdrant, ticker, finnhub_key)
    articles = qdrant.articles_by_query(ticker, query)
    articles_info = []
    for article in articles:
        articles_info.append(
            {
                "publish_date": datetime.fromtimestamp(
                    article.payload["publish_timestamp"], tz=UTC
                ).strftime("%Y-%m-%d"),
                "text": article.payload["text"],
            }
        )
    return articles_info


def get_quote(finnhub_key: str, ticker: str) -> dict:
    ticker = ticker.strip().upper()
    quote = fetch_quote(ticker, finnhub_key)
    if quote["c"] == 0:
        return {
            "error": f"No quote found for ticker {ticker}. Check if the ticker is correct."
        }
    return {
        "current_price": quote["c"],
        "change": quote["d"],
        "change_percent": quote["dp"],
        "high": quote["h"],
        "low": quote["l"],
        "open": quote["o"],
        "previous_close": quote["pc"],
        "quote_time": datetime.fromtimestamp(quote["t"], tz=UTC).strftime(
            "%Y-%m-%d %H:%M UTC"
        ),
    }
