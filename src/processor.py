import sys

import duckdb

from src.queries import AGGREGATE_SQL, TOP_CTR_SQL, TOP_CPA_SQL


def run(input_path: str) -> tuple:
    """
    Reads the CSV at input_path, aggregates by campaign_id, and returns
    (top_ctr_df, top_cpa_df) as pandas DataFrames.

    Uses an in-process DuckDB connection with a VIEW so the aggregation
    result is computed once and reused by both ranking queries.
    """
    con = duckdb.connect()
    try:
        con.execute(
            f"CREATE VIEW aggregated AS {AGGREGATE_SQL.format(input_path=input_path)}"
        )
        top_ctr_df = con.execute(TOP_CTR_SQL).df()
        top_cpa_df = con.execute(TOP_CPA_SQL).df()
    finally:
        con.close()

    if top_ctr_df.empty:
        print("Warning: no data rows found — output files will be empty.", file=sys.stderr)

    return top_ctr_df, top_cpa_df
