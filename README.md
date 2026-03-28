# Ad Performance Aggregator — FV-SEC001

A CLI tool that processes a large CSV file (~1 GB, ~26.8 M rows) of advertising performance data and produces two ranked reports: top-10 campaigns by CTR and top-10 campaigns by lowest CPA.

---

## Setup

**Requirements:** Python 3.11+

```bash
# Clone and enter the project
cd fv-sec-001-software-engineer

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt
```

---

## How to Run

```bash
python3 aggregator.py --input input/ad_data.csv --output results/
```


| Argument   | Description                                                                |
| ---------- | -------------------------------------------------------------------------- |
| `--input`  | Path to the input CSV file                                                 |
| `--output` | Directory where output files are written (created automatically if absent) |


**Output files:**


| File                    | Description                                                         |
| ----------------------- | ------------------------------------------------------------------- |
| `results/top10_ctr.csv` | Top 10 campaigns by highest CTR                                     |
| `results/top10_cpa.csv` | Top 10 campaigns by lowest CPA (zero-conversion campaigns excluded) |


**Example terminal output:**

```
Processing: input/ad_data.csv
  Written: results/top10_ctr.csv
  Written: results/top10_cpa.csv
Done in 1.46s | Peak memory: 0.4 MB
```

---

## Run with Docker

No Python installation required — only Docker.

**1. Build the image**

```bash
docker build -t ad-aggregator .
```

**2. Run against the 1 GB file**

```bash
docker run --rm \
  -v "$(pwd)/input":/app/input \
  -v "$(pwd)/results":/app/results \
  ad-aggregator \
  --input input/ad_data.csv \
  --output results/
```


| Flag                               | Purpose                                                       |
| ---------------------------------- | ------------------------------------------------------------- |
| `--rm`                             | Remove the container automatically after it exits             |
| `-v "$(pwd)/input":/app/input`     | Mount local `input/` folder into the container                |
| `-v "$(pwd)/results":/app/results` | Mount local `results/` folder — output files are written here |


Output files land in `results/` on the host machine exactly as with the local run.

> **Note:** The 1 GB CSV is never baked into the image — it is mounted at runtime via `-v`. The image only contains `aggregator.py`, `src/`, and the installed dependencies.

---

## Libraries Used


| Library                             | Version | Purpose                                           |
| ----------------------------------- | ------- | ------------------------------------------------- |
| [duckdb](https://duckdb.org)        | 1.5.1   | Core aggregation engine                           |
| [pandas](https://pandas.pydata.org) | 3.0.1   | DataFrame returned by DuckDB `.df()`, CSV writing |
| [pytest](https://pytest.org)        | 9.0.2   | Test framework                                    |


---

## Performance — 1 GB File

Measured on the actual `input/ad_data.csv` (~995 MB, 26,843,545 rows):


| Metric                   | Result     |
| ------------------------ | ---------- |
| **Processing time**      | **1.46 s** |
| **Peak memory (Python)** | **0.4 MB** |


> Peak memory is measured via `tracemalloc`, which tracks Python-level allocations only. DuckDB manages its own internal buffers natively and streams the CSV without materialising it into Python memory.

---

## Design Decisions

### Why DuckDB instead of Pandas or Polars

This task is a pure OLAP aggregation: `GROUP BY campaign_id + SUM + ORDER BY + LIMIT 10`. DuckDB is purpose-built for exactly this workload.

- **Memory**: `read_csv()` in DuckDB streams the file in chunks; the full 995 MB dataset never enters Python memory. Peak Python memory stayed at 0.4 MB for the entire 26 M-row run.
- **Speed**: 1.46 s for 995 MB. DuckDB's vectorised execution engine processes columnar data in bulk rather than row by row.
- **Readability**: The aggregation logic is expressed in four lines of SQL (`GROUP BY`, `NULLIF`, `CASE WHEN`, `ORDER BY`) which any engineer can read at a glance.
- **Correctness**: `NULLIF(SUM(impressions), 0)` prevents division-by-zero for CTR; `CASE WHEN SUM(conversions) > 0` returns NULL for CPA when there are no conversions, and the `WHERE CPA IS NOT NULL` clause in `TOP_CPA_SQL` automatically excludes those rows.

### SQL as named constants (`src/queries.py`)

All three queries (`AGGREGATE_SQL`, `TOP_CTR_SQL`, `TOP_CPA_SQL`) are defined as module-level string constants. This means the SQL is importable and testable in isolation — unit tests in `tests/test_processor.py` create an in-memory DuckDB connection and execute the constants directly, without going through the full pipeline.

### `CREATE VIEW` instead of `CREATE TABLE`

The aggregated result is registered as a `VIEW`, not a `TABLE`. A VIEW does not materialise data; it is a named query that is re-evaluated when referenced. Both `TOP_CTR_SQL` and `TOP_CPA_SQL` reference the same `aggregated` view, which means the aggregation plan is shared and the CSV is scanned only once.

### Explicit schema in `read_csv`

The `columns` parameter in `read_csv` declares the expected types (`BIGINT`, `DOUBLE`, `VARCHAR`) explicitly. Without this, DuckDB infers types from the first rows and falls back to `VARCHAR` on empty files, which causes a `BinderException` at `SUM(VARCHAR)`. Explicit schema makes the query robust to empty input.

---

## AI Development Approach — Agent Skill

This project was developed using **Cursor AI** with a custom **Agent Skill** — a structured knowledge file that gives the AI persistent, project-specific context across the entire development session.

### What is an Agent Skill

An Agent Skill is a `SKILL.md` file stored under `.cursor/skills/` that the AI reads automatically when it is relevant to the current task. Rather than re-explaining the project constraints in every prompt, the skill encodes them once and the agent applies them consistently throughout all interactions.

### Skill created for this project

```
.cursor/skills/ad-performance-aggregator/
├── SKILL.md              # Main skill — project context, stack, SQL patterns, test requirements
├── duckdb-reference.md   # DuckDB API reference (lazy-loaded when needed)
└── docker-reference.md   # Dockerfile and volume-mount patterns
```

`**SKILL.md` encodes:**


| Section                 | Content                                                                  |
| ----------------------- | ------------------------------------------------------------------------ |
| Project context         | Input schema, file size (~995 MB, 26.8 M rows), output spec              |
| Recommended stack       | DuckDB over Polars/Pandas, with explicit rationale                       |
| Implementation workflow | 11-step checklist executed one step at a time for review                 |
| SQL patterns            | `NULLIF` for CTR, `CASE WHEN` for CPA, `CREATE VIEW` over `CREATE TABLE` |
| Output format           | Exact column order, numeric precision (CTR 4dp, CPA 2dp)                 |
| Error handling          | 6 edge cases mapped to specific handling strategies                      |
| Testing requirements    | 7 required test cases, in-memory DuckDB fixture pattern                  |
| PROMPTS.md requirements | Verbatim from the exam spec — file name, raw format, no editing          |
| Submission checklist    | 9-point pre-submission gate                                              |


### How it shaped the development workflow

```
Exam spec (README.md)
        │
        ▼
  Agent Skill created        ← encodes all constraints once
  (SKILL.md + references)
        │
        ▼
  Step-by-step implementation ← AI reads skill on every prompt;
  (11 steps, each reviewed)     no repeated context-setting needed
        │
        ▼
  Bug caught by tests         ← empty CSV schema inference failure
  → fix applied to SQL        ← explicit `columns` param added
        │
        ▼
  Non-determinism found       ← two runs produced different rankings
  → tiebreaker added to SQL   ← `ORDER BY ..., campaign_id ASC`
```

### Why this approach

- **Consistency**: every prompt shares the same understanding of constraints (file size, output format, PROMPTS.md rules) without repetition
- **Reviewability**: step-by-step execution lets each change be inspected before proceeding
- **Traceability**: all 15 prompts are recorded in `PROMPTS.md` exactly as typed, demonstrating the iterative reasoning process

---

## Running Tests

```bash
source .venv/bin/activate
pytest tests/ -v
```

**Test suite summary:**


| File                      | Tests  | Scope                                                |
| ------------------------- | ------ | ---------------------------------------------------- |
| `tests/test_processor.py` | 18     | Unit — SQL constants tested via in-memory DuckDB     |
| `tests/test_scenarios.py` | 35     | Integration — full pipeline, CLI, writer, edge cases |
| **Total**                 | **53** | All pass in ~1.8 s                                   |


---

## Project Structure

```
fv-sec-001-software-engineer/
├── aggregator.py           # CLI entry point
├── src/
│   ├── queries.py          # SQL constants: AGGREGATE_SQL, TOP_CTR_SQL, TOP_CPA_SQL
│   ├── processor.py        # DuckDB connection, CREATE VIEW, execute queries
│   └── writer.py           # Write DataFrame to CSV with correct column order
├── tests/
│   ├── test_processor.py   # Unit tests for SQL logic (in-memory DuckDB)
│   ├── test_scenarios.py   # Integration / scenario tests
│   └── fixtures/
│       └── sample.csv      # 4-row fixture for tests
├── results/
│   ├── top10_ctr.csv       # Output: top 10 by CTR
│   └── top10_cpa.csv       # Output: top 10 by lowest CPA
├── requirements.txt
├── Dockerfile
├── PROMPTS.md              # AI prompts used during development
└── README.md
```

