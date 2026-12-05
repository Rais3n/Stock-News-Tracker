import time
from datetime import UTC, datetime, timedelta

from rag.qdrant_store import QdrantStore
from src.ingestion import ingest

CACHE: dict[str, float] = {}
CACHE_TTL_SECONDS = 3600


def ensure_fresh_news(qdrant: QdrantStore, ticker: str, finnhub_key: str) -> None:
    timestamp = time.time()
    now = datetime.now(UTC)
    if timestamp - CACHE.get(ticker, 0) > CACHE_TTL_SECONDS:
        week_ago = (now - timedelta(days=7)).strftime("%Y-%m-%d")
        ingest(
            qdrant,
            ticker,
            date_from=week_ago,
            date_to=now.strftime("%Y-%m-%d"),
            api_key=finnhub_key,
        )
        CACHE[ticker] = timestamp
