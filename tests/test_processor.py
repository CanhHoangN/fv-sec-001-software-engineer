"""
Unit tests for the SQL aggregation queries.

Uses in-memory DuckDB with fixture CSV — never the 1GB file, never processor.run().
Each test class exercises one SQL constant (AGGREGATE_SQL, TOP_CTR_SQL, TOP_CPA_SQL)
in isolation so failures point directly to the broken query.
"""
import pandas as pd
import pytest
import duckdb

from src.queries import AGGREGATE_SQL, TOP_CTR_SQL, TOP_CPA_SQL

FIXTURE = "tests/fixtures/sample.csv"

# Fixture data reference:
#   CMP001: 2 rows → impressions=15000, clicks=600, spend=1200.0, conversions=50
#   CMP002: 1 row  → impressions=20000, clicks=200, spend=400.0,  conversions=20
#   CMP003: 1 row  → impressions=0,     clicks=0,   spend=0.0,    conversions=0


@pytest.fixture
def con():
    """In-memory DuckDB connection with the aggregated VIEW pre-created."""
    c = duckdb.connect()
    c.execute(f"CREATE VIEW aggregated AS {AGGREGATE_SQL.format(input_path=FIXTURE)}")
    yield c
    c.close()


def _row(con: duckdb.DuckDBPyConnection, campaign_id: str) -> pd.Series:
    """Fetch a single campaign row from the aggregated VIEW."""
    df = con.execute(
        "SELECT * FROM aggregated WHERE campaign_id = ?", [campaign_id]
    ).fetchdf()
    assert not df.empty, f"campaign_id '{campaign_id}' not found in aggregated view"
    return df.iloc[0]


# ── AGGREGATE_SQL ──────────────────────────────────────────────────────────────

class TestAggregation:
    def test_aggregation_sums_correctly(self, con):
        """CMP001 has two fixture rows — all metrics must be summed."""
        row = _row(con, "CMP001")
        assert row["total_impressions"] == 15000
        assert row["total_clicks"]      == 600
        assert row["total_spend"]       == pytest.approx(1200.0, abs=0.01)
        assert row["total_conversions"] == 50

    def test_single_row_campaign_unchanged(self, con):
        """CMP002 has one row — values should pass through without change."""
        row = _row(con, "CMP002")
        assert row["total_impressions"] == 20000
        assert row["total_clicks"]      == 200
        assert row["total_spend"]       == pytest.approx(400.0, abs=0.01)
        assert row["total_conversions"] == 20

    def test_all_campaigns_present(self, con):
        """Every campaign_id in the fixture must appear exactly once."""
        ids = set(
            con.execute("SELECT campaign_id FROM aggregated").fetchdf()["campaign_id"]
        )
        assert ids == {"CMP001", "CMP002", "CMP003"}

    def test_no_duplicate_campaign_rows(self, con):
        """GROUP BY must produce one row per campaign_id."""
        df = con.execute("SELECT campaign_id FROM aggregated").fetchdf()
        assert df["campaign_id"].nunique() == len(df)


# ── CTR ────────────────────────────────────────────────────────────────────────

class TestCTR:
    def test_ctr_calculation(self, con):
        """CTR = total_clicks / total_impressions = 600 / 15000 = 0.04."""
        assert _row(con, "CMP001")["CTR"] == pytest.approx(0.04, abs=1e-4)

    def test_ctr_calculation_cmp002(self, con):
        """CTR = 200 / 20000 = 0.01."""
        assert _row(con, "CMP002")["CTR"] == pytest.approx(0.01, abs=1e-4)

    def test_zero_impressions_no_division_error(self, con):
        """CMP003 impressions=0 — NULLIF guard must return NULL, not raise an error."""
        assert pd.isna(_row(con, "CMP003")["CTR"])


# ── CPA ────────────────────────────────────────────────────────────────────────

class TestCPA:
    def test_cpa_calculation(self, con):
        """CPA = total_spend / total_conversions = 1200.0 / 50 = 24.0."""
        assert _row(con, "CMP001")["CPA"] == pytest.approx(24.0, abs=0.01)

    def test_cpa_calculation_cmp002(self, con):
        """CPA = 400.0 / 20 = 20.0."""
        assert _row(con, "CMP002")["CPA"] == pytest.approx(20.0, abs=0.01)

    def test_cpa_null_when_zero_conversions(self, con):
        """CMP003 conversions=0 — CASE WHEN must produce NULL, not divide."""
        assert pd.isna(_row(con, "CMP003")["CPA"])


# ── TOP_CTR_SQL ────────────────────────────────────────────────────────────────

class TestTopCTR:
    @pytest.fixture(autouse=True)
    def top_ctr(self, con):
        self.df = con.execute(TOP_CTR_SQL).fetchdf()

    def test_top10_ctr_sorted_descending(self):
        """Non-null CTR values must be strictly descending."""
        non_null = self.df["CTR"].dropna().tolist()
        assert non_null == sorted(non_null, reverse=True)

    def test_top10_ctr_limit_10(self):
        """Result must not exceed 10 rows."""
        assert len(self.df) <= 10

    def test_top10_ctr_first_row_has_highest_ctr(self):
        """CMP001 (CTR=0.04) must rank above CMP002 (CTR=0.01)."""
        non_null = self.df.dropna(subset=["CTR"])
        assert non_null.iloc[0]["campaign_id"] == "CMP001"


# ── TOP_CPA_SQL ────────────────────────────────────────────────────────────────

class TestTopCPA:
    @pytest.fixture(autouse=True)
    def top_cpa(self, con):
        self.df = con.execute(TOP_CPA_SQL).fetchdf()

    def test_top10_cpa_sorted_ascending(self):
        """CPA values must be strictly ascending."""
        cpa = self.df["CPA"].tolist()
        assert cpa == sorted(cpa)

    def test_top10_cpa_excludes_zero_conversions(self):
        """CMP003 (0 conversions → NULL CPA) must be absent."""
        assert "CMP003" not in self.df["campaign_id"].values

    def test_top10_cpa_no_null_cpa(self):
        """WHERE CPA IS NOT NULL — every returned row must have a value."""
        assert self.df["CPA"].notna().all()

    def test_top10_cpa_limit_10(self):
        """Result must not exceed 10 rows."""
        assert len(self.df) <= 10

    def test_top10_cpa_first_row_is_lowest_cpa(self):
        """CMP002 (CPA=20.0) must rank above CMP001 (CPA=24.0)."""
        assert self.df.iloc[0]["campaign_id"] == "CMP002"
        assert self.df.iloc[0]["CPA"] == pytest.approx(20.0, abs=0.01)
