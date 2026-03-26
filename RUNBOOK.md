# Runbook

## Fresh setup

1. Create virtual environment
2. Install requirements
3. Set `.env`
4. Run ingestion
5. Build vector store
6. Run API
7. Test `/docs`

## Commands

### Create virtual environment
```bash
python -m venv .venv
source .venv/bin/activate
```

### Install dependencies
```bash
pip install -r requirements.txt
```

### Ingest Excel to MongoDB
```bash
python scripts/ingest_excel.py
```

### Build vector store
```bash
python scripts/build_vector_store.py
```

### Run tests
```bash
python -m scripts.test_rag_answer
```

### Run API
```bash
uvicorn app.main:app --reload
```

## API smoke tests

### Health
`GET /health/`

### Ask
```json
{
  "question": "inspection for Noel Nettey"
}
```

```json
{
  "question": "show converted jobs from Home Solutions"
}
```

```json
{
  "question": "tell me about inspection 29N736"
}
```

## Common issues

### Import errors
Run from project root using module syntax when needed:
```bash
python -m scripts.test_rag_answer
```

### Mongo connection issues
Check:
- `MONGO_URI`
- network access / IP allowlist in Atlas
- DB and collection names in `.env`

### Gemini or SDK warnings
Current submission version keeps the working implementation. Warnings are non-blocking.

### Vector store missing
Rebuild using:
```bash
python scripts/build_vector_store.py
```
