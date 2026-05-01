# ReceiptBuddy Intelligence Service

AI-powered analytics, business chat, and report generation.

## Responsibilities

- AI chat with business context (RAG via Ollama + Qdrant)
- Dashboard KPIs and expense analytics
- Expense/attendance/inventory CSV export reports
- Financial summary calculations

## API Endpoints

### AI Chat
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/ai/chat` | Ask business questions with RAG context |
| GET | `/api/ai/health` | Check Ollama/Qdrant availability |

### Analytics
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/analytics/kpis` | Dashboard KPIs (expenses, attendance %, low stock, etc.) |
| GET | `/api/analytics/expense-trends` | Monthly expense trends (`?months=6`) |
| GET | `/api/analytics/category-breakdown` | Expense breakdown by category |

### Reports
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/reports/expenses` | Expense report (JSON/CSV, date filterable) |
| GET | `/api/reports/attendance` | Attendance report |
| GET | `/api/reports/inventory` | Inventory report (JSON/CSV) |
| GET | `/api/reports/financial-summary` | Financial summary for dashboard |

## Tech Stack

- **Framework**: FastAPI (Python 3.12)
- **Database**: PostgreSQL
- **Vector DB**: Qdrant (for RAG embeddings)
- **LLM**: Ollama (gemma4 or any compatible model)
- **Embeddings**: nomic-embed-text-v1.5

## Quick Start

```bash
docker build -t receiptbuddy-intelligence .

docker run -p 8004:8004 \
  -e DATABASE_URL=postgresql://user:pass@host:5432/receiptbuddy \
  -e SECRET_KEY=your-secret \
  receiptbuddy-intelligence
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes | — | PostgreSQL connection string |
| `SECRET_KEY` | Yes | — | JWT signing secret |
| `OLLAMA_URL` | No | `http://localhost:11434` | LLM endpoint |
| `LLM_MODEL` | No | `gemma4:e4b` | Chat model |
| `QDRANT_HOST` | No | `localhost` | Vector database host |
| `QDRANT_PORT` | No | `6333` | Vector database port |

## AI Chat Context

The chat endpoint gathers live business context before responding:
- Total expenses & record count
- Active employee count
- Today's attendance
- Low stock items
- Pending leave requests

## Dependencies

- `receiptbuddy-common` — shared library
- PostgreSQL 16+, Qdrant, Ollama (optional)
