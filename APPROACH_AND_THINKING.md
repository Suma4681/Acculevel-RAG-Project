# Project Thinking and Step-by-Step Approach

## How I approached the problem

I did not start by jumping directly into LLM code. The first goal was to understand the assignment as a data systems problem rather than just a prompting problem.

My working thought process was:

1. get the data into a reliable store
2. validate that storage is correct
3. make the data retrievable
4. only then generate answers with an LLM
5. expose the final system through an API

This approach helped avoid a common mistake in RAG projects: trying to solve data and retrieval problems with prompting alone.

## Step 1: Understand the source before designing the system

The dataset looked simple at first because it came as an Excel file, but after inspection it became clear that:
- fields were inconsistent
- state values were mixed
- status columns had different meanings
- source values were messy
- franchise values were coded
- some fields were missing

Because of this, I treated the source as messy operational data rather than a clean analytical table.

## Step 2: Choose MongoDB for structured storage

I chose MongoDB because:
- it can store semi-structured records easily
- the data looked operational and sparse in places
- it was a quick fit for an evolving schema
- exact lookup by fields like customer name and inspection ID would be straightforward

I did not want to force an early rigid SQL schema before understanding the inconsistencies in the data.

## Step 3: Build ingestion first, not the LLM first

I intentionally started with ingestion because a RAG system is only as good as the data it can retrieve.

The ingestion step focused on:
- reading the Excel file
- preserving source columns
- cleaning obvious issues
- generating `inspection_id` from `uuid`
- writing records into MongoDB

If ingestion is wrong, every downstream step becomes unreliable:
- retrieval fails
- answers fail
- validation becomes meaningless

## Step 4: Validate source-to-target mapping

I did not want to assume ingestion was correct just because the script ran.

So I explicitly checked:
- source rows vs MongoDB rows
- source columns vs stored fields
- missing inspection IDs
- whether `inspection_id` was correctly derived from `uuid`

This gave me confidence that the system was answering over the real dataset, not a distorted version of it.

## Step 5: Build the vector store only after storage was stable

Once MongoDB ingestion and validation were working, I transformed records into text documents for semantic search.

Each record was converted into:
- a `page_content` text representation
- metadata fields such as inspection ID, customer, city, state, job type, final status, and source

Then I built the Chroma vector store.

## Step 6: Learn where semantic retrieval is weak

At first, semantic retrieval worked well for questions like:
- waterproofing jobs in Wisconsin
- cancelled jobs from Home Solutions

But it struggled with exact entity questions like:
- inspection for Noel Nettey
- inspection 29N736

### Key insight
Vector search is good for meaning similarity, but weak for exact names, IDs, and coded fields.

## Step 7: Add hybrid retrieval

Instead of relying only on Chroma, I added exact retrieval paths in MongoDB for:
- inspection IDs
- UUID-like queries
- customer names
- franchise codes
- sources
- job type and status combinations where possible

Then I kept vector retrieval as a fallback and supplement.

This was the step that made the system feel reliable rather than demo-like.

## Step 8: Use the LLM only after retrieval, not before

I treated Gemini as a reasoning and answer-generation layer, not as a data lookup engine.

The system first retrieves records, then sends those records to the model with strict instructions:
- use only retrieved records
- do not invent facts
- do not invent inspection IDs

This reduced hallucinations and made the answers traceable.

## Step 9: Build the FastAPI layer last

Only after the ingestion, retrieval, and answer generation logic worked reliably did I expose the system through FastAPI.

This kept the API layer simple because it only needed to:
- accept the user question
- call the service layer
- return the grounded response

## Step 10: Keep the API output simple for submission

I considered returning richer structured results, but for submission I kept the response to:
- question
- answer
- inspection_ids

This was enough to show:
- the system works
- the answer is grounded
- traceability exists

## Important thinking principles used in this project

### 1. Do not invent business rules
The data contained ambiguous values, especially for:
- franchise codes
- source values
- state anomalies

I avoided inventing mappings unless I was confident. Instead, I preserved source truth and added safe query-time normalization where appropriate.

### 2. Solve retrieval problems with retrieval design first
When exact questions failed, I did not try to solve them with more prompting. I improved:
- inspection ID lookup
- customer lookup
- state normalization
- query routing

### 3. Prefer stability over late refactoring
Once the system was working end to end, I avoided last-minute SDK migrations or big schema redesigns because the risk of breaking the project was higher than the likely benefit.

## Biggest trade-offs I accepted

- Correctness over prettiness
- Hybrid logic over architectural simplicity
- Preserve source truth over aggressive standardization
- Sample-based answers over full analytical aggregation

## What I would improve with more time

- richer structured API response
- better source normalization once domain rules are known
- broader analytics pipeline for summary questions
- migration away from deprecated SDKs
- more robust entity extraction beyond regex-based patterns

## Final reflection

The most important lesson in this project was that a strong RAG system is not mostly about the LLM. It is about:
- reliable ingestion
- honest data handling
- retrieval design
- grounded output
- clear trade-offs
