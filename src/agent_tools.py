from datetime import UTC, datetime
from functools import partial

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


def build_tools(qdrant: QdrantStore, finnhub_key: str) -> dict:
    tools = {
        "descriptions": [
            {
                "type": "function",
                "function": {
                    "name": "search_news",
                    "description": "Search recent news articles about a company by meaning. "
                    "Returns up to 5 articles most similar to the query, each with publish_date (YYYY-MM-DD) and text (headline - summary). "
                    "Returns an empty list if nothing relevant was found or the ticker is unknown.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "ticker": {
                                "type": "string",
                                "description": "Stock ticker symbol, e.g. 'AAPL'.",
                            },
                            "query": {
                                "type": "string",
                                "description": "What to look for in the news, in English, e.g. 'AI features' or 'layoffs'.",
                            },
                        },
                        "required": ["ticker", "query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_quote",
                    "description": "Get the latest stock quote for a ticker. "
                    "Returns current_price, change, change_percent, high, low, open, previous_close (USD) and quote_time (UTC). "
                    "quote_time may be old when the market is closed. Returns an error field if the ticker is unknown.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "ticker": {
                                "type": "string",
                                "description": "Stock ticker symbol, e.g. 'AAPL'.",
                            },
                        },
                        "required": ["ticker"],
                    },
                },
            },
        ],
        "functions": {
            "search_news": partial(search_news, qdrant=qdrant, finnhub_key=finnhub_key),
            "get_quote": partial(get_quote, finnhub_key=finnhub_key),
        },
    }
    return tools
