# Inspection Data RAG System

## Overview

This project is a Retrieval-Augmented Generation (RAG) system built to answer questions over inspection and job data. The dataset was provided as an Excel file and contained operational, customer, source, franchise, location, and status information. The goal was not only to load the data into a database, but to make it queryable through an API that returns grounded answers backed by inspection IDs.

The final system combines:
- structured storage in MongoDB
- semantic retrieval through Chroma
- answer generation through Gemini
- a FastAPI endpoint for user queries

The design favors correctness, grounding, and practical handling of messy real-world data over flashy output formatting.

## What the system does

A user sends a natural language question such as:

```json
{
  "question": "show converted jobs from Home Solutions"
}
```

The system:
1. inspects the question for exact entities such as inspection IDs or customer names
2. runs exact retrieval against MongoDB when possible
3. falls back to semantic retrieval using the vector store
4. combines relevant records
5. prompts Gemini to answer only from the retrieved records
6. returns a grounded answer plus the inspection IDs used to support it

## Architecture

### 1. Data ingestion layer
- Source file: Excel workbook
- Output store: MongoDB Atlas
- Key goal: preserve source fields while making the data queryable

### 2. Validation layer
- row count validation between Excel and MongoDB
- column validation between source and stored records
- explicit handling for missing `uuid`
- derived `inspection_id` created from `uuid`

### 3. Retrieval layer
- exact retrieval through MongoDB
- semantic retrieval through Chroma
- combined retrieval strategy for better coverage

### 4. LLM layer
- Gemini receives only retrieved records
- prompt constrains the model to answer only from those records
- output includes supporting inspection IDs

### 5. API layer
- FastAPI endpoint: `POST /ask`
- health endpoint: `GET /health`
- Swagger UI available at `/docs`

## Repository structure

```text
Acculevel_rag/
├── app/
│   ├── main.py
│   ├── routes/
│   │   ├── ask.py
│   │   └── health.py
│   ├── schemas/
│   │   ├── request_schema.py
│   │   └── response_schema.py
│   └── services/
│       └── rag_service.py
├── data/
│   └── data.xlsx
├── scripts/
│   ├── ingest_excel.py
│   ├── build_vector_store.py
│   ├── test_mongo.py
│   ├── test_retrieval.py
│   └── test_rag_answer.py
├── vector_store/
├── .env
└── requirements.txt
```

## Installation and setup

### 1. Clone the repository
```bash
git clone <your-repo-url>
cd Acculevel_rag
```

### 2. Create and activate a virtual environment

macOS/Linux:
```bash
python -m venv .venv
source .venv/bin/activate
```

Windows:
```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Create `.env`

```env
MONGO_URI=<your_mongodb_connection_string>
MONGO_DB=acculevel
MONGO_COLLECTION=inspections
GEMINI_API_KEY=<your_gemini_api_key>
```

### 5. Ingest the Excel file into MongoDB
```bash
python scripts/ingest_excel.py
```

### 6. Build the vector store
```bash
python scripts/build_vector_store.py
```

### 7. Run the API
```bash
uvicorn app.main:app --reload
```

### 8. Open Swagger UI
```text
http://127.0.0.1:8000/docs
```

## API usage

### Health check
```http
GET /health/
```

Response:
```json
{"status": "ok"}
```

### Ask endpoint
```http
POST /ask/
Content-Type: application/json
```

Request:
```json
{
  "question": "inspection for Noel Nettey"
}
```

Response:
```json
{
  "question": "inspection for Noel Nettey",
  "answer": "Noel Nettey has an inspection for a Waterproofing job in Menomonee Falls, WI. The final status of the job is Converted Job.",
  "inspection_ids": ["0086CA"]
}
```

## Example queries tested

- What inspections came from Home Solutions?
- show me jobs from franchise SEMO
- inspection for Noel Nettey
- tell me about inspection 29N736
- what is the status of uuid 0086CA
- show converted jobs from Home Solutions
- show cancelled jobs from Leads Forward
- show jobs from Modernize in Missouri
- show converted jobs from franchise CWI in Wisconsin
- show jobs from franchise PA in Pennsylvania

## Data quality issues observed

The dataset is operationally useful, but structurally messy.

### 1. Inconsistent state values
Examples:
- `WI`
- `Wisconsin`
- `MI`
- `Michigan`
- `MO`
- `Missouri`

There were also noisy values that looked like malformed entries rather than true state values.

### 2. Multiple status columns with different meanings
The dataset had both:
- `new_status`
- `finalstatus`

After profiling values, it became clear that `finalstatus` better reflected the real business outcome in many cases.

### 3. Franchise codes were opaque
Values such as:
- `CWI`
- `NIL`
- `SEMO`
- `SWMO`
- `PA`

These looked like business abbreviations. Since no official mapping was provided, the system preserved them as-is rather than inventing full expansions.

### 4. Source values were not standardized
Examples:
- Home Solutions
- Modernize
- Acculevel Website
- Home Advisor
- Leads Forward
- Google LSA
- Phone call - website
- CAMP_PPC_* values

### 5. Missing values
Some records had missing `uuid`, missing `job_type`, or sparse cancellation-related fields.

## How accuracy was handled

### Source-to-target validation
During ingestion, the following checks were performed:
- Excel row count compared with MongoDB row count
- source column count compared with MongoDB fields
- confirmation that all original source columns were preserved
- confirmation that `inspection_id` was mapped from `uuid`
- explicit reporting of rows with missing `inspection_id`

### Grounding strategy
Answers are generated only from retrieved records. The model is instructed not to invent facts or inspection IDs.

### Inspection IDs as evidence
Every answer includes `inspection_ids` so a reviewer can verify traceability.

## Prompting strategy

The prompt was intentionally kept strict and simple.

Goals:
- force use of retrieved context only
- avoid hallucinations
- keep output parseable
- keep answer quality stable under API usage

Instead of relying on a highly complex system prompt, the implementation uses a constrained answer format:
- `Answer:`
- `Inspection IDs:`

This made parsing reliable and easier to debug.

## Trade-offs and design decisions

### Trade-off 1: Hybrid retrieval instead of pure vector retrieval
**Decision:** combine exact MongoDB retrieval with semantic vector retrieval.

**Why:** vector search alone was weak for exact customer names and inspection IDs.

**Benefit:** better precision for names, IDs, franchise codes, and other structured fields.

**Cost:** more logic and more code paths to maintain.

### Trade-off 2: Preserve raw data instead of aggressively standardizing it
**Decision:** keep source values in MongoDB mostly unchanged.

**Why:** there were many ambiguous fields and no business rules were provided.

**Benefit:** avoids injecting incorrect assumptions into the dataset.

**Cost:** retrieval logic needed normalization at query time.

### Trade-off 3: Use query-time normalization for obvious cases
**Decision:** normalize obvious state variants like `WI` and `Wisconsin` during retrieval.

**Why:** this improves matching without rewriting the source data.

**Benefit:** more reliable filtering for user questions.

**Cost:** only partial normalization was safe; not every messy value could be standardized confidently.

### Trade-off 4: Limit result set to a small number of records
**Decision:** typically retrieve around 5 records.

**Why:** keeps prompt size reasonable and improves generation focus.

**Benefit:** lower token usage and faster responses.

**Cost:** broad summary questions are based on retrieved samples, not full-dataset analytics.

### Trade-off 5: Keep the current SDK versions for submission stability
**Decision:** do not refactor deprecated SDK warnings right before submission.

**Why:** the system was functioning correctly and late dependency changes risked breaking the project.

**Benefit:** stable submitted version.

**Cost:** runtime warnings remain and should be addressed in future cleanup.

## Known limitations

- Broad analytical questions are based on retrieved context, not full aggregation over the whole dataset.
- Some dirty source values remain unresolved because no business rules were provided.
- Franchise codes are preserved as-is and may not be intuitive without organizational context.
- Current implementation surfaces non-blocking dependency warnings.
- The API response is intentionally simple rather than fully normalized into nested result objects.

## Future improvements

- migrate from `google.generativeai` to `google.genai`
- migrate Chroma import to `langchain-chroma`
- add richer structured results in the API response
- add entity extraction for more query patterns
- add caching
- add true aggregation for summary questions
- expand normalization for sources and locations once business rules are confirmed

## Tech stack

- Python
- FastAPI
- MongoDB Atlas
- Chroma
- LangChain
- Google Gemini

## Why this project matters

This project is a practical example of building an AI system on top of messy, real-world operational data.

It shows:
- ingestion thinking
- data validation
- careful handling of ambiguity
- hybrid retrieval design
- grounding and traceability
- API delivery for end-to-end use
