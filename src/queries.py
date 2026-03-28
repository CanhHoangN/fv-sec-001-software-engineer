# SQL constants for the ad performance aggregation pipeline.
# All queries are defined here as module-level constants so they can be
# imported and tested independently of the processor.

# {input_path} is a format placeholder — replaced at runtime with the actual file path.
# read_csv streams the file without loading it fully into RAM.
# ignore_errors=true silently skips malformed rows.
AGGREGATE_SQL = """
    SELECT
        campaign_id,
        SUM(impressions)                                              AS total_impressions,
        SUM(clicks)                                                   AS total_clicks,
        ROUND(SUM(spend), 2)                                          AS total_spend,
        SUM(conversions)                                              AS total_conversions,
        ROUND(
            SUM(clicks)::DOUBLE / NULLIF(SUM(impressions), 0),
            4
        )                                                             AS CTR,
        CASE
            WHEN SUM(conversions) > 0
            THEN ROUND(SUM(spend) / SUM(conversions), 2)
            ELSE NULL
        END                                                           AS CPA
    FROM read_csv(
        '{input_path}',
        header        = true,
        ignore_errors = true,
        columns = {{
            'campaign_id':  'VARCHAR',
            'date':         'VARCHAR',
            'impressions':  'BIGINT',
            'clicks':       'BIGINT',
            'spend':        'DOUBLE',
            'conversions':  'BIGINT'
        }}
    )
    GROUP BY campaign_id
"""

# Reads from the VIEW named "aggregated" created in processor.py.
# Secondary sort by campaign_id ensures deterministic output when CTR values are tied
# after rounding to 4 decimal places.
TOP_CTR_SQL = """
    SELECT *
    FROM aggregated
    ORDER BY CTR DESC, campaign_id ASC
    LIMIT 10
"""

# Excludes campaigns where CPA is NULL (i.e. zero conversions).
# Secondary sort by campaign_id ensures deterministic output when CPA values are tied
# after rounding to 2 decimal places.
TOP_CPA_SQL = """
    SELECT *
    FROM aggregated
    WHERE CPA IS NOT NULL
    ORDER BY CPA ASC, campaign_id ASC
    LIMIT 10
"""
