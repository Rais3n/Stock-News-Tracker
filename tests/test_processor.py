import pytest

from app.models import Article
from src.processor import format_news


@pytest.fixture
def valid_news() -> dict:
    return {
        "category": "company",
        "datetime": 1764892800,
        "headline": "Apple unveils new AI features for iPhone",
        "id": 137000001,
        "image": "",
        "related": "AAPL",
        "source": "Reuters",
        "summary": "Apple announced a set of AI tools coming to iOS next year.",
        "url": "https://finnhub.io/api/news?id=abc123",
    }


@pytest.fixture
def second_news() -> dict:
    return {
        "category": "company",
        "datetime": 1764896400,
        "headline": "Apple shares rise after analyst upgrade",
        "id": 137000002,
        "image": "",
        "related": "AAPL",
        "source": "Bloomberg",
        "summary": "An analyst raised the price target for Apple stock.",
        "url": "https://finnhub.io/api/news?id=def456",
    }


def test_maps_finnhub_fields_to_article(valid_news):
    result = format_news([valid_news], "AAPL")
    assert len(result) == 1
    assert result[0] == Article(
        id=137000001,
        ticker="AAPL",
        summary=valid_news["summary"],
        headline=valid_news["headline"],
        publish_timestamp=valid_news["datetime"],
        url=valid_news["url"],
        source=valid_news["source"],
    )


def test_dedup_keeps_first_article_with_same_headline(valid_news, second_news):
    second_news["headline"] = valid_news["headline"]
    result = format_news([valid_news, second_news], "AAPL")
    assert len(result) == 1
    assert result[0].id == valid_news["id"]


@pytest.mark.parametrize("field", ["id", "url"])
def test_drop_article_with_missing_field(valid_news, second_news, field):
    second_news[field] = None
    result = format_news([valid_news, second_news], "AAPL")
    assert len(result) == 1
    assert result[0].id == valid_news["id"]


@pytest.mark.parametrize("headline", ["", "      "])
def test_drop_article_with_blank_headline(second_news, headline):
    second_news["headline"] = headline
    assert format_news([second_news], "AAPL") == []


@pytest.mark.parametrize("url", ["", "      "])
def test_drop_article_with_blank_url(valid_news, second_news, url):
    second_news["url"] = url
    result = format_news([valid_news, second_news], "AAPL")
    assert len(result) == 1
    assert result[0].id == valid_news["id"]
