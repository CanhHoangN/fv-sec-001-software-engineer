# DuckDB Reference — Large CSV Processing

## Reading CSV Files Directly

DuckDB never loads the full file into RAM — it streams and applies aggregations on the fly.

```sql
-- Auto-detect schema
FROM read_csv('file.csv', header = true)

-- Explicit schema (safer for production)
FROM read_csv('file.csv',
    header      = true,
    columns     = {
        'campaign_id':  'VARCHAR',
        'date':         'VARCHAR',
        'impressions':  'BIGINT',
        'clicks':       'BIGINT',
        'spend':        'DOUBLE',
        'conversions':  'BIGINT'
    },
    ignore_errors = true   -- skip malformed rows
)
```

## Aggregation Pattern

```sql
SELECT
    campaign_id,
    SUM(impressions) AS total_impressions,
    SUM(clicks)      AS total_clicks,
    SUM(spend)       AS total_spend,
    SUM(conversions) AS total_conversions
FROM read_csv('file.csv', header = true)
GROUP BY campaign_id
```

## NULL-Safe Division (avoid zero division)

```sql
-- NULLIF returns NULL when denominator is 0, preventing division error
SUM(clicks)::DOUBLE / NULLIF(SUM(impressions), 0) AS CTR
```

## Conditional NULL (CPA)

```sql
CASE
    WHEN SUM(conversions) > 0
    THEN SUM(spend) / SUM(conversions)
    ELSE NULL
END AS CPA
```

## Rounding

```sql
ROUND(value, 4)  -- 4 decimal places for CTR
ROUND(value, 2)  -- 2 decimal places for CPA, total_spend
```

## CREATE VIEW for Reuse

Register aggregation result as a view so top-CTR and top-CPA queries share the same computation:

```python
con = duckdb.connect()
con.execute(f"CREATE VIEW aggregated AS {AGGREGATE_SQL.format(input_path=path)}")
top_ctr = con.execute(TOP_CTR_SQL).df()
top_cpa = con.execute(TOP_CPA_SQL).df()
```

## Export to CSV

```python
# Option A: via pandas .df()
df = con.execute("SELECT * FROM aggregated").df()
df.to_csv("output.csv", index=False)

# Option B: DuckDB native COPY (faster, no pandas needed)
con.execute("COPY (SELECT * FROM aggregated ORDER BY CTR DESC LIMIT 10) TO 'top10_ctr.csv' (HEADER, DELIMITER ',')")
```

## In-Memory Testing

```python
import duckdb

con = duckdb.connect()  # no file = fully in-memory
con.execute("CREATE TABLE t AS SELECT * FROM read_csv('tests/fixtures/sample.csv', header=true)")
result = con.execute("SELECT COUNT(*) FROM t").fetchone()
```

## Performance Tips

| Tip | Detail |
|-----|--------|
| Use `CREATE VIEW` not `CREATE TABLE` | VIEW does not materialize; TABLE would copy data into RAM |
| Close connection after use | `con.close()` releases all resources |
| Use `ignore_errors = true` | Silently skips malformed rows without crashing |
| Avoid `SELECT *` on large views | Always project only needed columns |
