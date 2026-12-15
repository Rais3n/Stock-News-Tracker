import logging
from datetime import UTC, datetime

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException

from app.exceptions import ArticlesNotFoundError
from app.models import AskRequest, AskResponse, TickerSummary
from rag.qdrant_store import QdrantStore
from src.agent_tools import build_tools
from src.config import load_api_key
from src.summary import ticker_summary
from src.tool_calling import ask_with_tools
from user_operations.auth import router

load_dotenv()
FINNHUB_API_KEY = load_api_key("FINNHUB_API_KEY")
OPENROUTER_API_KEY = load_api_key("OPENROUTER_API_KEY")
AI_MODEL = "nvidia/nemotron-3.5-super-vl:free"
ASK_SYSTEM_PROMPT = (
    "You are a financial news assistant for US stocks. "
    "Current date and time: {current_time} UTC.\n"
    "Rules:\n"
    "- Use the tools to get facts. Do not invent prices, dates or news.\n"
    "- When calling search_news, write a full, specific query "
    "(for example 'Apple iPhone sales in China'), not a single word.\n"
    "- If the tools return nothing useful, say that you have no data. "
    "Do not guess.\n"
    "- Prices from get_quote may be old when the market is closed. "
    "Compare quote_time with the current time and mention it if needed.\n"
    "- If the question is not about stocks or companies, say briefly "
    "that you only answer questions about stocks.\n"
    "- Answer in the language of the question. Be concise. "
    "Do not end with a question or an offer of further help."
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Stock News Tracker",
    description="Fetches stock news from Finnhub, stores it in a vector database and answers questions about it with an LLM.",
)
app.include_router(router)

qdrant = QdrantStore()
TOOLS = build_tools(qdrant, FINNHUB_API_KEY)


@app.get("/summary/{ticker}")
def get_summary(ticker: str) -> TickerSummary:
    ticker = ticker.upper().strip()
    try:
        result = ticker_summary(
            qdrant, ticker, FINNHUB_API_KEY, OPENROUTER_API_KEY, AI_MODEL
        )
    except ArticlesNotFoundError as e:
        raise HTTPException(
            status_code=404, detail=f"No recent news found for ticker {ticker}."
        ) from e
    except RuntimeError as e:
        logger.exception("Summary failed for ticker %s", ticker)
        raise HTTPException(
            status_code=502, detail="Upstream service error. Please try again later."
        ) from e
    return result


@app.post("/ask")
def ask(request: AskRequest) -> AskResponse:
    date = datetime.now(UTC)
    try:
        model_response = ask_with_tools(
            request.question,
            AI_MODEL,
            OPENROUTER_API_KEY,
            TOOLS,
            ASK_SYSTEM_PROMPT.format(current_time=date.strftime("%Y-%m-%d %H:%M")),
        )
    except RuntimeError as e:
        logger.exception("Failed to answer question: %s", request.question)
        raise HTTPException(
            status_code=502,
            detail="Could not generate an answer. An external service failed. Try again later.",
        ) from e
    answer = AskResponse(answer=model_response, generated_at=date)
    return answer
