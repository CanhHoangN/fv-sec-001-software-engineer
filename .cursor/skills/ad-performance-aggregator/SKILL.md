---
name: ad-performance-aggregator
description: Implements a memory-efficient CLI tool to process large CSV advertising datasets (~1GB, ~26M rows). Aggregates campaign performance metrics and outputs top-10 CTR and lowest-CPA reports using DuckDB SQL engine for maximum aggregation performance. Use when working on the FV-SEC001 interview challenge, building CSV aggregation pipelines, writing large-file data processors in Python, or generating ad analytics reports. Also handles PROMPTS.md tracking requirements when AI coding assistants are used.
---

# Ad Performance Aggregator — FV-SEC001

## Project Context

- **Input**: `input/ad_data.csv` — ~995 MB, ~26.8 million rows
- **Schema**: `campaign_id, date, impressions, clicks, spend, conversions`
- **Output**: `results/top10_ctr.csv`, `results/top10_cpa.csv`
- **CLI**: `python aggregator.py --input <path> --output <dir>`
- **Language rule**: All code comments, docstrings, and test descriptions must be written in **English only**. No Vietnamese in source code.

---

## Recommended Stack

| Component | Choice | Reason |
|-----------|--------|--------|
| Language | Python 3.11+ | Broad support, rich ecosystem |
| Core library | **DuckDB** | Purpose-built OLAP engine; queries CSV directly without loading into RAM; fastest for GROUP BY aggregation |
| CLI | `argparse` | Built-in, no extra deps |
| Testing | `pytest` | Standard, well-supported |
| Container | Docker | Optional but valued by reviewer |

**Do not use Pandas** — it loads the full file into RAM, causing memory failure on 1GB input.
**Do not use Polars** for this task — DuckDB outperforms Polars on pure GROUP BY aggregation and produces cleaner, more readable SQL code.

---

## Implementation Workflow

Follow these steps in order:

```
- [ ] Step 1: Set up project structure
- [ ] Step 2: Implement DuckDB connection and SQL queries as named constants
- [ ] Step 3: Aggregate metrics by campaign_id with GROUP BY
- [ ] Step 4: Compute CTR (NULLIF guard) and CPA (CASE WHEN) inside SQL
- [ ] Step 5: Generate top-10 CTR output (ORDER BY CTR DESC LIMIT 10)
- [ ] Step 6: Generate top-10 lowest-CPA output (WHERE CPA IS NOT NULL ORDER BY CPA ASC LIMIT 10)
- [ ] Step 7: Implement CLI with argparse
- [ ] Step 8: Add error handling and edge cases
- [ ] Step 9: Write tests using in-memory DuckDB with fixture CSV
- [ ] Step 10: Write README with processing time and peak memory
- [ ] Step 11: Update PROMPTS.md (if using AI)
```

---

## Project Structure

```
fv-sec-001-software-engineer/
├── aggregator.py           # CLI entry point
├── src/
│   ├── __init__.py
│   ├── processor.py        # Core aggregation logic
│   └── writer.py           # CSV output logic
├── tests/
│   ├── __init__.py
│   ├── test_processor.py
│   └── fixtures/
│       └── sample.csv      # Small fixture for tests
├── results/
│   ├── top10_ctr.csv
│   └── top10_cpa.csv
├── input/
│   └── ad_data.csv
├── requirements.txt
├── Dockerfile
├── README.md
└── PROMPTS.md              # MANDATORY if AI tools were used
```

---

## Core Aggregation Logic

DuckDB reads the CSV directly via `read_csv()` — no file is loaded into RAM upfront. Define all SQL as named module-level constants so they are testable and not buried in functions.

```python
import duckdb

# src/queries.py — all SQL defined as constants
AGGREGATE_SQL = """
    SELECT
        campaign_id,
        SUM(impressions)                                              AS total_impressions,
        SUM(clicks)                                                   AS total_clicks,
        ROUND(SUM(spend), 2)                                          AS total_spend,
        SUM(conversions)                                              AS total_conversions,
        ROUND(SUM(clicks)::DOUBLE / NULLIF(SUM(impressions), 0), 4)  AS CTR,
        CASE
            WHEN SUM(conversions) > 0
            THEN ROUND(SUM(spend) / SUM(conversions), 2)
            ELSE NULL
        END                                                           AS CPA
    FROM read_csv('{input_path}', header = true, ignore_errors = true)
    GROUP BY campaign_id
"""

TOP_CTR_SQL = """
    SELECT * FROM aggregated
    ORDER BY CTR DESC
    LIMIT 10
"""

TOP_CPA_SQL = """
    SELECT * FROM aggregated
    WHERE CPA IS NOT NULL
    ORDER BY CPA ASC
    LIMIT 10
"""
```

```python
# src/processor.py
import duckdb
from src.queries import AGGREGATE_SQL, TOP_CTR_SQL, TOP_CPA_SQL

def run(input_path: str) -> tuple:
    con = duckdb.connect()
    con.execute(
        f"CREATE VIEW aggregated AS {AGGREGATE_SQL.format(input_path=input_path)}"
    )
    top_ctr = con.execute(TOP_CTR_SQL).df()
    top_cpa = con.execute(TOP_CPA_SQL).df()
    con.close()
    return top_ctr, top_cpa
```

> Use `.df()` to get a pandas DataFrame for simple CSV export, or `.fetchdf()` on older DuckDB versions. Both are lightweight — only the top-10 rows land in memory.

---

## Output Format Requirements

**Exact column order** for both CSVs:

```
campaign_id, total_impressions, total_clicks, total_spend, total_conversions, CTR, CPA
```

### top10_ctr.csv
- Sort by `CTR` descending
- Take top 10
- Include all campaigns (even those with `CPA = null`)

### top10_cpa.csv
- **Exclude** campaigns where `total_conversions == 0` (CPA would be null)
- Sort by `CPA` ascending
- Take top 10

### Numeric precision
- `CTR`: 4 decimal places (e.g., `0.0500`)
- `CPA`: 2 decimal places (e.g., `20.00`)
- `total_spend`: 2 decimal places (e.g., `12500.50`)

---

## Error Handling Requirements

Handle these cases explicitly:

| Case | Action |
|------|--------|
| Input file not found | Print clear error message, exit with code 1 |
| Output directory does not exist | Create it automatically with `mkdir -p` |
| Malformed rows (non-numeric values) | Skip row, log a warning, continue |
| `impressions == 0` | CTR = 0 or null (avoid division by zero) |
| `conversions == 0` | CPA = null; exclude from top-10 CPA list |
| Empty CSV (no data rows) | Print warning, write empty output files |

---

## CLI Interface

```bash
python aggregator.py --input input/ad_data.csv --output results/
```

```python
import argparse

parser = argparse.ArgumentParser(description="Ad Performance Aggregator")
parser.add_argument("--input",  required=True, help="Path to input CSV file")
parser.add_argument("--output", required=True, help="Directory for output CSV files")
args = parser.parse_args()
```

---

## Testing Requirements

Use an **in-memory DuckDB connection** with a small fixture CSV — never the 1GB file.

**Fixture** (`tests/fixtures/sample.csv`):

```
campaign_id,date,impressions,clicks,spend,conversions
CMP001,2025-01-01,10000,500,1000.00,50
CMP001,2025-01-02,5000,100,200.00,0
CMP002,2025-01-01,20000,200,400.00,20
CMP003,2025-01-01,0,0,0.00,0
```

**Test pattern** — pass fixture path to the same SQL constants:

```python
import pytest, duckdb
from src.queries import AGGREGATE_SQL, TOP_CTR_SQL, TOP_CPA_SQL

FIXTURE = "tests/fixtures/sample.csv"

@pytest.fixture
def con():
    c = duckdb.connect()
    c.execute(f"CREATE VIEW aggregated AS {AGGREGATE_SQL.format(input_path=FIXTURE)}")
    yield c
    c.close()
```

**Required test cases:**

```python
def test_aggregation_sums_correctly(con)          # CMP001 total_impressions = 15000
def test_ctr_calculation(con)                     # CMP001 CTR = 600/15000 = 0.0400
def test_cpa_null_when_zero_conversions(con)       # CMP003 CPA is NULL
def test_top10_ctr_sorted_descending(con)          # first row has highest CTR
def test_top10_cpa_excludes_zero_conversions(con)  # CMP003 not in CPA result
def test_top10_cpa_sorted_ascending(con)           # first row has lowest CPA
def test_zero_impressions_no_division_error(con)   # CMP003: CTR is NULL, no crash
```

---

## README.md Requirements

The submitted README must include:

1. **Setup instructions** — how to install dependencies
2. **How to run** — exact CLI command
3. **Libraries used** — with versions
4. **Processing time** — actual measured time for the 1GB file
5. **Peak memory usage** — measured via `tracemalloc` or `memory_profiler`
6. **Brief explanation** of non-obvious design choices (e.g., why DuckDB over Polars/Pandas)

Measure performance like this:

```python
import time, tracemalloc

tracemalloc.start()
start = time.time()
# ... run aggregation ...
elapsed = time.time() - start
_, peak = tracemalloc.get_traced_memory()
print(f"Time: {elapsed:.2f}s | Peak memory: {peak / 1024 / 1024:.1f} MB")
```

---

## PROMPTS.md — Not Mandatory But Highly Valued

> **Not mandatory, but highly valued.** Since AI tools are being used in this project, always include this file. The reviewer uses it to evaluate how effectively you leverage AI tools.

### Requirements (from exam spec — follow exactly)
- File must be named **exactly** `PROMPTS.md` (no other format accepted, case-sensitive)
- Paste all prompts **as-is** — raw, unedited, exactly as typed
- Do **not** clean up, polish, or rewrite prompts before submitting
- Include prompts from ALL AI tools used (Cursor, ChatGPT, Copilot, etc.)

### Format

```markdown
# PROMPTS.md

## Session: [date] — [tool used, e.g., Cursor AI / Claude]

### Prompt 1
[Exact prompt text as typed]

### Prompt 2
[Exact prompt text as typed]

---

## Session: [date] — [another tool if used]
...
```

### What this file demonstrates to the reviewer
- How you decompose problems
- How you communicate requirements to AI
- Your problem-solving approach and iteration style

---

## Submission Checklist

Before submitting the GitHub repository link to `backoffice@flinters.vn`:

```
- [ ] aggregator.py runs with --input and --output flags
- [ ] results/top10_ctr.csv is present and correctly formatted
- [ ] results/top10_cpa.csv is present and correctly formatted
- [ ] All tests pass (pytest)
- [ ] README.md includes processing time and peak memory
- [ ] PROMPTS.md is present (if AI tools were used)
- [ ] Dockerfile is present (optional but recommended)
- [ ] No dead code, no commented-out blocks
- [ ] Repository is public on GitHub
```

---

## Additional Resources

- For DuckDB SQL patterns and CSV options, see [duckdb-reference.md](duckdb-reference.md)
- For Dockerfile and Docker usage, see [docker-reference.md](docker-reference.md)
