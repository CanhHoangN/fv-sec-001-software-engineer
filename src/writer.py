import os
import pandas as pd

COLUMN_ORDER = [
    "campaign_id",
    "total_impressions",
    "total_clicks",
    "total_spend",
    "total_conversions",
    "CTR",
    "CPA",
]


def write_csv(df: pd.DataFrame, output_dir: str, filename: str) -> None:
    """
    Writes df to output_dir/filename as CSV.
    Creates output_dir if it does not exist.
    Columns are written in the order required by the submission spec.
    """
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, filename)
    df[COLUMN_ORDER].to_csv(output_path, index=False)
    print(f"  Written: {output_path}")
