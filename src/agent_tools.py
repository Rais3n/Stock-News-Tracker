from datetime import datetime, UTC

from src.cache import ensure_fresh_news
from rag.qdrant_store import QdrantStore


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
