# SNT - Stock News Tracker

SNT collects company news from Finnhub, stores it in a Qdrant vector database and uses an LLM to summarize the news and answer questions about stocks.

- Fetches recent news for a ticker and stores it in Qdrant with bge-m3 embeddings. Near-duplicate articles are skipped.
- `/summary` turns the latest articles into a short AI summary with a list of sources.
- `/ask` runs an AI agent with tool calling: the model decides when to search the stored news and when to fetch the current stock price.

## How it works

```mermaid
flowchart LR
    S["GET /summary/{ticker}"] --> R{"News older<br/>than 1 h?"}
    A["POST /ask<br/>(LLM agent)"] -->|"search_news"| R
    A -->|"get_quote"| Q["Finnhub quote"]

    R -->|"yes"| F["Finnhub news<br/>(last 7 days)"]
    F --> P["Validate, clean,<br/>deduplicate"]
    P --> E["bge-m3<br/>embeddings"]
    E --> D[("Qdrant")]
    R -->|"no"| D

    D -->|"/summary: 15 latest"| L["LLM summary<br/>+ sources"]
    D -->|"/ask: search by question"| AA["Agent answer"]
    Q --> AA
```

## Endpoints
- `GET /summary/{ticker}` - Summarizes the latest news for the ticker (up to 15 most recent articles from the last 7 days) and returns the sources (headline, link, date).
- `POST /ask` - Answers a question about stocks. The agent can use two tools: semantic search over the stored news and a live price quote from Finnhub.
- `POST /register`, `POST /login` - User accounts. In progress.

Interactive API docs are available at `http://127.0.0.1:8000/docs`:

![API docs](docs/swagger.png)

## Tech stack
- **Language:** Python 3.12
- **API:** FastAPI, uvicorn
- **Data validation:** Pydantic
- **Vector database:** Qdrant (Docker)
- **Embeddings:** bge-m3 via sentence-transformers
- **LLM:** OpenRouter
- **News and prices:** Finnhub API
- **User accounts (in progress):** SQLite, SQLAlchemy
- **Tests:** pytest

## Getting started

### Requirements
- Python 3.12
- Docker
- Free Finnhub and OpenRouter API keys

### Installation
1. Clone the repository and open the created directory:
   ```bash
   git clone https://github.com/Rais3n/Stock-News-Tracker.git
   cd Stock-News-Tracker
   ```
2. Create a virtual environment:
   ```bash
   python -m venv .venv
   ```
3. Activate the environment:
   - Windows (PowerShell): `.venv\Scripts\Activate.ps1`
   - Linux / macOS: `source .venv/bin/activate`
4. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   The first installation downloads large packages (e.g. torch), so it may take a while.
   To run tests and the linter, install `requirements-dev.txt` instead (see [Development](#development)).
5. Start Docker and run Qdrant:
   ```bash
   docker compose up -d
   ```
6. Create the `.env` file from the template:
   - Windows (PowerShell): `Copy-Item .env.example .env`
   - Linux / macOS: `cp .env.example .env`

   Then open `.env` and replace `your_api_key` with your own keys:
   - `FINNHUB_API_KEY` (about 30 seconds): sign up at https://finnhub.io/register. It is free, and the key is shown on your dashboard right after signing up.
   - `OPENROUTER_API_KEY` (about 1 minute): sign up at https://openrouter.ai and create a key on the Keys page. Free models need no payment method, so you can skip that step. The key is shown only once, so copy it right away. Without a card added, nothing can be charged.
7. Start the server:
   ```bash
   python -m uvicorn main:app
   ```
   The first start downloads the bge-m3 embedding model (about 4.3 GB), so it may take a while.
8. Open the interactive API documentation (Swagger UI) at `http://127.0.0.1:8000/docs`.

### Example use
The first request for a ticker may take a few minutes, because the news embeddings are computed on the CPU.

#### `GET /summary/AAPL`
Response (shortened):
```json
{
  "ticker": "AAPL",
  "summary": "Apple posted a record year in 2026, soaring about 29% to 30% and crushing the rest of the Magnificent Seven, with shares sitting near their highs. Analyst Dan Ives called Apple the single best buy and forecast a price range of $450 to $500 per share. At the same time, Apple faces risks from rising memory costs and a squeezed margin outlook, which test the bull case even as the company supports its stock with huge buybacks. A separate market article noted that nearly every S&P 500 stock was falling during a broad sell-off tied to inflation and turmoil at Nvidia, creating some tension with Apple's strong individual performance. Apple is also named among key players in a forecast for the AI-powered sleep tech device market. Overall sentiment is mixed but leans positive, reflecting strong recent performance alongside valuation and cost concerns.",
  "sources": [
    {
      "headline": "Stock market sell-off wipes $1 trillion off Wall Street as Nvidia slides and Anthropic jumps",
      "url": "https://finnhub.io/api/news?id=74b6bc932ea7e5fed9376bfbe4b2fcb7032d16ba84468af4aa9b0c78de08edd2",
      "date": "2026-12-10T17:52:29Z"
    },
    ...
  ],
  "generated_at": "2026-12-10T18:25:08.056221Z"
}
```
The `url` links redirect to the original articles through Finnhub.

#### `POST /ask`
Request body:
```json
{
  "question": "Why did NVDA stock move today? Check the latest news and the current price."
}
```
Response:
```json
{
  "answer": "NVDA is trading at **$125.62**, down **$7.20 (−5.42%)** today (quote time: 2026-12-10 18:31 UTC), opening near $131.67 and hitting a low of $125.56.\n\nRecent news points to a broad risk-off session driven by inflation data and Fed policy:\n- The Dow dropped ~1,000 points on a CPI inflation report, with Broadcom and Nvidia cited as key movers.\n- Markets were weighed ahead of Jensen Huang’s closed-door congressional hearing and the latest Fed outlook.\n- The Fed raised rates to 4%–4.25% and signaled two more hikes for 2027, adding pressure on high-multiple tech/AI stocks.\n\nNo Nvidia-specific earnings or company announcement stood out in the latest headlines; the move appears tied to macro inflation/Fed news and sector-wide AI-trade volatility rather than a company-specific catalyst.",
  "generated_at": "2026-12-10T18:31:12.615364Z"
}
```

## Development
Install the development dependencies (includes `requirements.txt`, pytest and ruff):
```bash
pip install -r requirements-dev.txt
```
- Run tests: `python -m pytest`
- Lint and format: `ruff check .` and `ruff format .`

## Limitations

- Finnhub returns at most 250 articles per request and silently cuts off the rest, so the oldest news from the 7-day window is not saved to the database.
- The news freshness cache lives only in memory and is cleared on restart, so the first request after a restart always calls Finnhub.
- `/summary/{ticker}` uses the 15 latest articles. For big tickers (NVDA, AAPL) this covers only the last few hours, not the whole week.
- `/ask` search has no date filter, so answers may be based on old articles.
- Auth is not finished yet. On a fresh clone, `/register` returns `500` because the database tables are not created.

## Who did what

- **Patryk**: chose the tech for search (Finnhub, bge-m3, Qdrant), wrote the first version of the embedding and Qdrant setup, user registration and login (in progress)
- **Emanuel**:
  - Finnhub client: fetching, validating and cleaning news
  - storing articles in Qdrant with semantic deduplication, search by ticker and by question
  - news cache so the app does not call Finnhub on every request
  - `/summary`: LLM summary of the latest news with sources
  - `/ask`: agent with tool calling (news search, live stock quote)
  - error handling, tests, docker-compose, README
  