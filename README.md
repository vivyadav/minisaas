# Mini AI SaaS Backend

A mini AI SaaS backend system built with **FastAPI**, **PostgreSQL**, **LangChain**, and **Llama 3.2** featuring user management, API key authentication, usage tracking, rate limiting, and an AI-powered Q&A endpoint.

## Tech Stack

| Component        | Technology                          |
|------------------|-------------------------------------|
| Framework        | FastAPI                             |
| Database         | PostgreSQL                          |
| ORM              | SQLAlchemy                          |
| Auth             | JWT (python-jose) + bcrypt          |
| AI/LLM           | Llama 3.2 via Ollama                |
| Embeddings       | sentence-transformers (MiniLM-L6)   |
| Vector Store     | FAISS                               |
| Orchestration    | LangChain                           |
| Containerization | Docker + Docker Compose             |

---

## Architecture Overview

```
Client Request
     |
     v
[ FastAPI App ]
     |
     +---> [ Rate Limiting Middleware ] -- checks request count per user
     |
     +---> [ Usage Tracking Middleware ] -- logs every API call
     |
     +---> [ Auth Layer ]
     |        +---> JWT Bearer Token (signup/login/api-key endpoints)
     |        +---> X-API-Key Header (users/usage/ask endpoints)
     |
     +---> [ Routers ]
     |        +---> /auth    (signup, login, api-key management)
     |        +---> /users   (CRUD operations)
     |        +---> /usage   (usage logs and stats)
     |        +---> /ask     (AI Q&A)
     |
     +---> [ QA Engine (LangChain + Llama 3.2) ]
              +---> FAISS Vector Store (semantic search)
              +---> Ollama LLM (answer generation)
```

---

## Project Structure

```
Minisaas/
├── app/
│   ├── data/
│   │   └── knowledge_base.json       # AI knowledge base (15 tech topics)
│   ├── middleware/
│   │   ├── rate_limiter.py            # Rate limiting middleware
│   │   └── usage_tracker.py           # Usage tracking middleware
│   ├── routers/
│   │   ├── auth.py                    # Auth endpoints (signup, login, api-key)
│   │   ├── qa.py                      # AI Q&A endpoint (/ask)
│   │   ├── usage.py                   # Usage tracking endpoints
│   │   └── users.py                   # User CRUD endpoints
│   ├── services/
│   │   ├── auth.py                    # Password hashing, JWT, API key generation
│   │   └── qa_engine.py              # LangChain + FAISS + Llama 3.2 QA engine
│   ├── config.py                      # Environment configuration
│   ├── database.py                    # SQLAlchemy engine and session
│   ├── dependencies.py                # FastAPI dependency injection (auth)
│   ├── main.py                        # Application entry point
│   ├── models.py                      # SQLAlchemy models (User, ApiKey, UsageLog)
│   └── schemas.py                     # Pydantic request/response schemas
├── .env.example                       # Environment variables template
├── .gitignore
├── docker-compose.yml                 # Docker multi-container setup
├── Dockerfile                         # Python container config
├── README.md
└── requirements.txt                   # Python dependencies
```

---

## Step-by-Step Explanation

### Step 1: Configuration (`app/config.py`)

Loads environment variables from `.env` file using `python-dotenv`:

- **DATABASE_URL** — PostgreSQL connection string
- **SECRET_KEY** — Used to sign JWT tokens
- **ALGORITHM** — JWT signing algorithm (HS256)
- **ACCESS_TOKEN_EXPIRE_MINUTES** — Token expiry (default: 30 min)
- **RATE_LIMIT_PER_MINUTE** — Max requests per user per minute (default: 10)

### Step 2: Database Setup (`app/database.py`)

Creates a SQLAlchemy engine connected to PostgreSQL and provides a `get_db()` dependency that yields a database session per request and closes it after.

### Step 3: Models (`app/models.py`)

Three database tables:

| Table        | Columns                                                    | Purpose                  |
|--------------|------------------------------------------------------------|--------------------------|
| **users**    | id (UUID), name, email, hashed_password, is_active, created_at | Store user accounts     |
| **api_keys** | id (UUID), key, user_id (FK), is_active, created_at       | Store API keys per user  |
| **usage_logs** | id (UUID), user_id (FK), endpoint, method, timestamp     | Track API usage per user |

Relationships:
- `User` has many `ApiKey` (one-to-many, cascade delete)
- `User` has many `UsageLog` (one-to-many, cascade delete)

### Step 4: Schemas (`app/schemas.py`)

Pydantic models for request validation and response serialization:

- **SignupRequest** — name, email, password
- **LoginRequest** — email, password
- **TokenResponse** — access_token, token_type
- **UserResponse** — id, name, email, is_active, created_at
- **ApiKeyResponse** — id, key, is_active, created_at
- **UsageLogResponse** — id, user_id, endpoint, method, timestamp
- **QuestionRequest** — question (string)
- **AnswerResponse** — question, answer, context, confidence

### Step 5: Authentication Service (`app/services/auth.py`)

Core auth functions:

| Function              | Purpose                                         |
|-----------------------|-------------------------------------------------|
| `hash_password()`     | Hashes password using bcrypt                    |
| `verify_password()`   | Verifies plain password against bcrypt hash     |
| `create_access_token()` | Creates JWT token with user ID, email, and expiry |
| `decode_access_token()` | Decodes and validates JWT token                |
| `generate_api_key()`  | Generates `sk-{64-char-hex}` API key            |
| `get_user_by_email()` | Looks up user by email                          |
| `get_user_by_api_key()` | Looks up user by API key                      |

### Step 6: Dependencies (`app/dependencies.py`)

Two FastAPI dependency functions for protecting endpoints:

1. **`get_current_user()`** — Extracts and validates `Authorization: Bearer <JWT>` header. Used by auth endpoints (create/list API keys).

2. **`get_user_from_api_key()`** — Extracts and validates `X-API-Key` header. Used by user, usage, and Q&A endpoints.

### Step 7: Middleware

#### Rate Limiter (`app/middleware/rate_limiter.py`)

- Runs on every request
- Checks the `X-API-Key` header
- Counts requests from that user in the last 60 seconds
- Returns **429 Too Many Requests** if limit exceeded

#### Usage Tracker (`app/middleware/usage_tracker.py`)

- Runs after the response is generated
- If the request had an `X-API-Key` and the response was successful (status < 400), logs the endpoint, method, and timestamp to the `usage_logs` table

### Step 8: Auth Router (`app/routers/auth.py`)

| Endpoint           | Auth Required | Description                                     |
|--------------------|---------------|-------------------------------------------------|
| `POST /auth/signup`  | None          | Creates user + auto-generates one API key       |
| `POST /auth/login`   | None          | Returns JWT access token                        |
| `POST /auth/api-key` | JWT Bearer    | Generates a new API key for the logged-in user  |
| `GET /auth/api-keys`  | JWT Bearer    | Lists all API keys for the logged-in user       |

### Step 9: Users Router (`app/routers/users.py`)

| Endpoint             | Auth Required | Description        |
|----------------------|---------------|--------------------|
| `POST /users`        | X-API-Key     | Create a new user  |
| `GET /users`         | X-API-Key     | List all users     |
| `GET /users/{id}`    | X-API-Key     | Get user by ID     |
| `DELETE /users/{id}` | X-API-Key     | Delete a user      |

### Step 10: Usage Router (`app/routers/usage.py`)

| Endpoint        | Auth Required | Description                          |
|-----------------|---------------|--------------------------------------|
| `GET /usage`    | X-API-Key     | Get last 100 usage logs for the user |
| `GET /usage/stats` | X-API-Key  | Get total request count for the user |

### Step 11: AI Q&A Engine (`app/services/qa_engine.py`)

This is the core AI component using **LangChain + FAISS + Llama 3.2**:

```
User Question
     |
     v
[ HuggingFace Embeddings (all-MiniLM-L6-v2) ]
     |
     v
[ FAISS Vector Store ] -- semantic similarity search
     |
     +---> confidence >= 0.45 --> [ Llama 3.2 generates answer FROM knowledge base context ]
     |
     +---> confidence < 0.45 --> [ Llama 3.2 answers DIRECTLY using its own knowledge ]
```

**Components:**

| Component                  | Purpose                                          |
|----------------------------|--------------------------------------------------|
| `HuggingFaceEmbeddings`   | Converts text to vectors using MiniLM-L6-v2      |
| `FAISS`                    | Fast vector similarity search over knowledge base |
| `OllamaLLM (llama3.2)`    | Generates natural language answers                |
| `PromptTemplate`           | Structures prompts for context-based answers      |
| `knowledge_base.json`      | 15 tech topics (Python, FastAPI, Docker, etc.)    |

**Two answer modes:**

1. **Knowledge Base Match** (confidence >= 0.45): Retrieves the best matching document and uses Llama 3.2 to generate a concise answer from that context.

2. **General Knowledge** (confidence < 0.45): No good match in the knowledge base, so Llama 3.2 answers the question directly using its own training knowledge.

### Step 12: Q&A Router (`app/routers/qa.py`)

| Endpoint    | Auth Required | Description                           |
|-------------|---------------|---------------------------------------|
| `POST /ask` | X-API-Key     | Ask any question, get an AI answer    |

### Step 13: Application Entry Point (`app/main.py`)

- Creates the FastAPI app with Swagger docs at `/docs`
- Registers middleware (rate limiter runs first, then usage tracker)
- Includes all routers (auth, users, usage, qa)
- Creates database tables on startup

---

## Setup & Installation

### Prerequisites

- Python 3.10+
- PostgreSQL running on `localhost:5432`
- Ollama installed with Llama 3.2 model

### 1. Clone and install

```bash
git clone <your-repo-url>
cd Minisaas
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your PostgreSQL credentials
```

### 3. Create the database

```bash
psql -U postgres -c "CREATE DATABASE minisaas;"
```

### 4. Install and setup Ollama

```bash
# Install Ollama (Linux)
curl -fsSL https://ollama.com/install.sh | sh

# Pull Llama 3.2 model
ollama pull llama3.2
```

### 5. Run the server

```bash
uvicorn app.main:app --host 0.0.0.0 --port 9090 --reload
```

The API is now live at `http://localhost:9090`. Swagger docs at `http://localhost:9090/docs`.

### Docker (alternative)

```bash
docker-compose up --build
```

---

## API Usage Flow

### 1. Sign Up

```bash
curl -X POST http://localhost:9090/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"name": "Vivek", "email": "vivek@example.com", "password": "vivek@123"}'
```

Response: User details with auto-generated API key.

### 2. Login (get JWT token)

```bash
curl -X POST http://localhost:9090/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "vivek@example.com", "password": "vivek@123"}'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiI...",
  "token_type": "bearer"
}
```

### 3. Create API Key (using JWT)

```bash
curl -X POST http://localhost:9090/auth/api-key \
  -H "Authorization: Bearer <your-jwt-token>"
```

Response:
```json
{
  "id": "uuid",
  "key": "sk-abc123...",
  "is_active": true,
  "created_at": "2026-04-09T12:00:00"
}
```

### 4. Ask a Question (using API key)

```bash
curl -X POST http://localhost:9090/ask \
  -H "X-API-Key: sk-your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is Python?"}'
```

Response:
```json
{
  "question": "What is Python?",
  "answer": "Python is a high-level, interpreted programming language known for its simplicity and readability...",
  "context": "Python",
  "confidence": 0.7654
}
```

### 5. Ask a General Question

```bash
curl -X POST http://localhost:9090/ask \
  -H "X-API-Key: sk-your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"question": "colour of sky"}'
```

Response:
```json
{
  "question": "colour of sky",
  "answer": "The color of the sky varies depending on the time of day and atmospheric conditions. During a clear day, the sky appears blue due to Rayleigh scattering...",
  "context": "general",
  "confidence": 0.356
}
```

### 6. Check Usage Stats

```bash
curl http://localhost:9090/usage/stats \
  -H "X-API-Key: sk-your-api-key"
```

---

## Rate Limiting

All API-key-authenticated endpoints are rate limited to **10 requests per minute** per user. Exceeding the limit returns:

```json
{
  "detail": "Rate limit exceeded. Maximum 10 requests per minute.",
  "retry_after_seconds": 60
}
```

---

## Database Schema

```
┌──────────────┐       ┌──────────────┐       ┌──────────────┐
│    users     │       │   api_keys   │       │  usage_logs  │
├──────────────┤       ├──────────────┤       ├──────────────┤
│ id (PK)      │──┐    │ id (PK)      │       │ id (PK)      │
│ name         │  ├───>│ user_id (FK) │       │ user_id (FK) │
│ email (UQ)   │  │    │ key (UQ)     │   ┌──>│ endpoint     │
│ hashed_pass  │  │    │ is_active    │   │   │ method       │
│ is_active    │  │    │ created_at   │   │   │ timestamp    │
│ created_at   │  └───────────────────────┘   └──────────────┘
└──────────────┘
```

---

## Environment Variables

| Variable                   | Default                                              | Description                |
|----------------------------|------------------------------------------------------|----------------------------|
| `DATABASE_URL`             | `postgresql://postgres:postgres@localhost:5432/minisaas` | PostgreSQL connection URL  |
| `SECRET_KEY`               | `your-super-secret-key-change-in-production`         | JWT signing secret         |
| `ALGORITHM`                | `HS256`                                              | JWT algorithm              |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30`                                              | JWT token expiry (minutes) |
| `RATE_LIMIT_PER_MINUTE`   | `10`                                                 | Max API requests per minute |

---

## Key Dependencies

| Package              | Purpose                                    |
|----------------------|--------------------------------------------|
| fastapi              | Web framework                              |
| uvicorn              | ASGI server                                |
| sqlalchemy           | ORM for PostgreSQL                         |
| python-jose          | JWT token encoding/decoding                |
| passlib + bcrypt     | Password hashing                           |
| langchain            | LLM orchestration framework                |
| langchain-ollama     | Ollama LLM integration                     |
| langchain-huggingface | HuggingFace embeddings                    |
| langchain-community  | FAISS vector store                         |
| faiss-cpu            | Fast vector similarity search              |
| sentence-transformers | Text embedding models                     |
