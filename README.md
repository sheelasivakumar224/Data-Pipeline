# DATA PIPELINE

A Python-based pipeline for processing LLM evaluation datasets reliably.

## Why I built this

LLM evaluation datasets can contain invalid records, duplicates, and thousands of samples that need to be processed and stored.

I built this system to handle this process without losing completed work when something goes wrong.

## What it does

- Reads evaluation data from JSONL files.
- Validates records using Pydantic.
- Separates invalid records and stores rejection reasons.
- Detects exact and conflicting duplicates.
- Processes records in configurable batches.
- Uses MongoDB checkpoints to resume interrupted jobs.
- Retries temporary database connection failures.
- Exposes ingestion and monitoring through a FastAPI.
- Tracks execution time, throughput, memory usage, and database persistence time.

## Tech Stack

Python 3.12 · FastAPI · MongoDB · PyMongo · Pydantic · Pytest · psutil

## Getting Started

**1. Clone the repository**

```bash
git clone <your-repository-url>
cd data_pipeline
```

**2. Install dependencies**

```bash
uv sync
```

**3. Configure MongoDB**

Create a `.env` file in the project root:

```env
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DATABASE=data_pipeline
MONGODB_TEST_DATABASE=test_data_pipeline
```

**4. Generate the sample dataset**

```bash
uv run python -m app.scripts.generate_dataset
```

**5. Run the pipeline**

```bash
uv run python -m app.scripts.run_ingestion
```

**6. Start the API**

```bash
uv run uvicorn app.api.main:app --reload
```

API documentation: `http://127.0.0.1:8000/docs`

**7. Run tests**

```bash
uv run python -m pytest
```

## Benchmark Results

Tested with a 10,000-record dataset and three different batch sizes, with three runs per configuration.

| Batch size | Avg. time | Throughput |
|---:|---:|---:|
| 250 | 3.54 sec | 2,835 records/sec |
| 500 | 3.36 sec | 2,978 records/sec |
| 1,000 | 3.49 sec | 2,869 records/sec |

Batch size 500 gave the best overall result in my local tests.

Detailed results: [`reports/BENCHMARK_ANALYSIS.md`](reports/BENCHMARK_ANALYSIS.md)

## Project Structure

```text
app/
  api/
  database/
  ingestion/
  integrity/
  processing/
  repositories/
  schemas/
  scripts/
  validation/

datasets/
reports/
tests/
```

## Current Scope

This project currently supports JSONL ingestion with MongoDB persistence and synchronous API processing. It is designed as a single-process pipeline, with a focus on reliable batch processing and recovery.
