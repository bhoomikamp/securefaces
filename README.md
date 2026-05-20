# SecureFaces 🔍

A production-style REST API for deepfake detection in video and audio media, built with **Python + FastAPI + PostgreSQL**.

![CI](https://github.com/bhoomikamp/securefaces/actions/workflows/ci.yml/badge.svg)

## Features

- **Bulk media upload** — submit up to 50 video/audio files in a single request
- **Async inference pipeline** — non-blocking CNN/RNN model invocation; results persisted to PostgreSQL
- **JWT authentication** — register, login, and secure all endpoints with Bearer tokens
- **Per-user analytics** — aggregate stats (total scans, deepfakes found, avg score, avg latency)
- **Structured logging + latency tracking** — every request logged with `request_id` and response time
- **GitHub Actions CI** — automated test + lint on every push
- **Docker Compose** — one command local setup

## Tech Stack

| Layer | Technology |
|---|---|
| API Framework | FastAPI |
| Database | PostgreSQL (async via SQLAlchemy + asyncpg) |
| Migrations | Alembic |
| Auth | JWT (PyJWT + bcrypt) |
| Testing | pytest + pytest-asyncio |
| CI/CD | GitHub Actions |
| Containerization | Docker + Docker Compose |

## Quick Start

### 1. Clone & configure

```bash
git clone https://github.com/bhoomikamp/securefaces.git
cd securefaces
cp .env.example .env
# Edit .env with your values
```

### 2. Run with Docker Compose

```bash
docker-compose up --build
```

API will be available at `http://localhost:8000`

### 3. Run locally (without Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Start Postgres, then:
alembic upgrade head
uvicorn app.main:app --reload
```

## API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | — | Service health check |
| `GET` | `/health/db` | — | Database connectivity check |
| `POST` | `/api/v1/users/register` | — | Register a new user |
| `POST` | `/api/v1/users/login` | — | Login and get JWT token |
| `GET` | `/api/v1/users/me` | ✅ | Get current user profile |
| `POST` | `/api/v1/detections/upload` | ✅ | Upload a single media file |
| `POST` | `/api/v1/detections/bulk-upload` | ✅ | Upload up to 50 files at once |
| `GET` | `/api/v1/detections/` | ✅ | List all detections (paginated) |
| `GET` | `/api/v1/detections/stats` | ✅ | Aggregate detection statistics |

Interactive docs: `http://localhost:8000/docs`

## Example Usage

```bash
# Register
curl -X POST http://localhost:8000/api/v1/users/register \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","username":"bhoomika","password":"secret123"}'

# Login
curl -X POST http://localhost:8000/api/v1/users/login \
  -F "username=you@example.com" -F "password=secret123"

# Upload a file for detection
curl -X POST http://localhost:8000/api/v1/detections/upload \
  -H "Authorization: Bearer <your-token>" \
  -F "file=@sample_video.mp4"

# Bulk upload
curl -X POST http://localhost:8000/api/v1/detections/bulk-upload \
  -H "Authorization: Bearer <your-token>" \
  -F "files=@video1.mp4" -F "files=@audio1.wav"
```

## Running Tests

```bash
pytest tests/ -v --cov=app
```

## Project Structure

```
securefaces/
├── app/
│   ├── api/routes/        # FastAPI route handlers
│   ├── core/              # Config, DB engine, security
│   ├── models/            # SQLAlchemy ORM models + Pydantic schemas
│   └── services/          # Business logic (detection, user, inference)
├── migrations/            # Alembic migration scripts
├── tests/                 # pytest test suite
├── .github/workflows/     # GitHub Actions CI
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

## Swapping in a Real ML Model

Replace the stub in `app/services/inference_service.py`:

```python
def _run_model(file_bytes: bytes, media_type: str) -> float:
    import tensorflow as tf
    model = tf.saved_model.load("models/deepfake_detector")
    tensor = preprocess(file_bytes, media_type)
    return float(model(tensor)["output_0"])
```

## License

MIT
