"""
Scenario tests — map 1:1 with the verification guide (Bước 1–6).

Bước 1: Project structure exists
Bước 2: Import chain works without error
Bước 3: Missing input file → exit code 1, error on stderr
Bước 4: Normal run with sample.csv → correct aggregated values
Bước 5: Output column order matches submission spec
Bước 6: Empty CSV → warning on stderr, exit code 0, empty files written
"""

import os
import subprocess
import sys

import pandas as pd
import pytest

from src import processor, writer

FIXTURE = "tests/fixtures/sample.csv"


# ---------------------------------------------------------------------------
# Bước 1 — Project structure
# ---------------------------------------------------------------------------

class TestProjectStructure:
    def test_aggregator_entry_point_exists(self):
        assert os.path.isfile("aggregator.py")

    def test_src_modules_exist(self):
        for name in ("src/__init__.py", "src/queries.py",
                     "src/processor.py", "src/writer.py"):
            assert os.path.isfile(name), f"Missing: {name}"

    def test_tests_fixtures_exist(self):
        assert os.path.isfile("tests/fixtures/sample.csv")

    def test_requirements_txt_exists(self):
        assert os.path.isfile("requirements.txt")

    def test_results_dir_exists(self):
        assert os.path.isdir("results")


# ---------------------------------------------------------------------------
# Bước 2 — Import chain
# ---------------------------------------------------------------------------

class TestImportChain:
    def test_queries_constants_are_non_empty(self):
        from src.queries import AGGREGATE_SQL, TOP_CTR_SQL, TOP_CPA_SQL
        assert AGGREGATE_SQL.strip()
        assert TOP_CTR_SQL.strip()
        assert TOP_CPA_SQL.strip()

    def test_processor_module_importable(self):
        from src import processor  # noqa: F401

    def test_writer_module_importable(self):
        from src import writer  # noqa: F401

    def test_aggregator_module_importable(self):
        import aggregator  # noqa: F401


# ---------------------------------------------------------------------------
# Bước 3 — Missing input file → exit code 1
# ---------------------------------------------------------------------------

class TestMissingInputFile:
    def test_exit_code_is_1(self):
        result = subprocess.run(
            [sys.executable, "aggregator.py",
             "--input", "does_not_exist.csv", "--output", "results/"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 1

    def test_error_message_on_stderr(self):
        result = subprocess.run(
            [sys.executable, "aggregator.py",
             "--input", "does_not_exist.csv", "--output", "results/"],
            capture_output=True,
            text=True,
        )
        assert "not found" in result.stderr.lower()

    def test_no_output_written_on_missing_file(self, tmp_path):
        subprocess.run(
            [sys.executable, "aggregator.py",
             "--input", "does_not_exist.csv",
             "--output", str(tmp_path)],
            capture_output=True,
        )
        assert not (tmp_path / "top10_ctr.csv").exists()
        assert not (tmp_path / "top10_cpa.csv").exists()


# ---------------------------------------------------------------------------
# Bước 4 — Normal run with sample.csv → correct aggregated values
# ---------------------------------------------------------------------------

class TestNormalRunWithFixture:
    @pytest.fixture(autouse=True)
    def results(self):
        self.top_ctr, self.top_cpa = processor.run(FIXTURE)

    # Return types
    def test_returns_dataframes(self):
        assert isinstance(self.top_ctr, pd.DataFrame)
        assert isinstance(self.top_cpa, pd.DataFrame)

    # CMP001 aggregates two rows correctly
    def test_cmp001_impressions_summed(self):
        row = self.top_ctr[self.top_ctr["campaign_id"] == "CMP001"].iloc[0]
        assert row["total_impressions"] == pytest.approx(15000.0)

    def test_cmp001_clicks_summed(self):
        row = self.top_ctr[self.top_ctr["campaign_id"] == "CMP001"].iloc[0]
        assert row["total_clicks"] == pytest.approx(600.0)

    def test_cmp001_spend_summed(self):
        row = self.top_ctr[self.top_ctr["campaign_id"] == "CMP001"].iloc[0]
        assert row["total_spend"] == pytest.approx(1200.0)

    def test_cmp001_conversions_summed(self):
        row = self.top_ctr[self.top_ctr["campaign_id"] == "CMP001"].iloc[0]
        assert row["total_conversions"] == pytest.approx(50.0)

    # CTR = total_clicks / total_impressions
    def test_cmp001_ctr_correct(self):
        row = self.top_ctr[self.top_ctr["campaign_id"] == "CMP001"].iloc[0]
        assert row["CTR"] == pytest.approx(0.04, abs=1e-4)

    def test_cmp002_ctr_correct(self):
        row = self.top_ctr[self.top_ctr["campaign_id"] == "CMP002"].iloc[0]
        assert row["CTR"] == pytest.approx(0.01, abs=1e-4)

    # CPA = total_spend / total_conversions
    def test_cmp001_cpa_correct(self):
        row = self.top_ctr[self.top_ctr["campaign_id"] == "CMP001"].iloc[0]
        assert row["CPA"] == pytest.approx(24.0, abs=0.01)

    def test_cmp002_cpa_correct(self):
        row = self.top_ctr[self.top_ctr["campaign_id"] == "CMP002"].iloc[0]
        assert row["CPA"] == pytest.approx(20.0, abs=0.01)

    # CMP003: zero impressions → CTR null; zero conversions → CPA null
    def test_zero_impressions_ctr_is_null(self):
        row = self.top_ctr[self.top_ctr["campaign_id"] == "CMP003"].iloc[0]
        assert pd.isna(row["CTR"])

    def test_zero_conversions_cpa_is_null(self):
        row = self.top_ctr[self.top_ctr["campaign_id"] == "CMP003"].iloc[0]
        assert pd.isna(row["CPA"])

    # top_ctr ranking
    def test_top_ctr_sorted_descending(self):
        non_null = self.top_ctr["CTR"].dropna().tolist()
        assert non_null == sorted(non_null, reverse=True)

    # top_cpa excludes null CPA
    def test_top_cpa_has_no_null_cpa(self):
        assert self.top_cpa["CPA"].notna().all()

    def test_top_cpa_excludes_cmp003(self):
        assert "CMP003" not in self.top_cpa["campaign_id"].values

    # top_cpa ranking
    def test_top_cpa_sorted_ascending(self):
        cpa_values = self.top_cpa["CPA"].tolist()
        assert cpa_values == sorted(cpa_values)

    # top_cpa correct order: CMP002 (20.0) before CMP001 (24.0)
    def test_top_cpa_first_row_is_lowest_cpa(self):
        assert self.top_cpa.iloc[0]["campaign_id"] == "CMP002"
        assert self.top_cpa.iloc[0]["CPA"] == pytest.approx(20.0, abs=0.01)


# ---------------------------------------------------------------------------
# Bước 5 — Column header order
# ---------------------------------------------------------------------------

EXPECTED_COLUMNS = [
    "campaign_id",
    "total_impressions",
    "total_clicks",
    "total_spend",
    "total_conversions",
    "CTR",
    "CPA",
]


class TestColumnOrder:
    def test_top_ctr_column_order(self, tmp_path):
        top_ctr, _ = processor.run(FIXTURE)
        writer.write_csv(top_ctr, str(tmp_path), "top10_ctr.csv")
        result = pd.read_csv(tmp_path / "top10_ctr.csv")
        assert list(result.columns) == EXPECTED_COLUMNS

    def test_top_cpa_column_order(self, tmp_path):
        _, top_cpa = processor.run(FIXTURE)
        writer.write_csv(top_cpa, str(tmp_path), "top10_cpa.csv")
        result = pd.read_csv(tmp_path / "top10_cpa.csv")
        assert list(result.columns) == EXPECTED_COLUMNS

    def test_writer_creates_output_dir(self, tmp_path):
        nested = tmp_path / "new" / "nested"
        top_ctr, _ = processor.run(FIXTURE)
        writer.write_csv(top_ctr, str(nested), "top10_ctr.csv")
        assert (nested / "top10_ctr.csv").is_file()


# ---------------------------------------------------------------------------
# Bước 6 — Empty CSV → warning on stderr, exit code 0, empty files written
# ---------------------------------------------------------------------------

class TestEmptyCSV:
    @pytest.fixture
    def empty_csv(self, tmp_path):
        p = tmp_path / "empty.csv"
        p.write_text("campaign_id,date,impressions,clicks,spend,conversions\n")
        return str(p)

    def test_empty_csv_returns_empty_dataframes(self, empty_csv):
        top_ctr, top_cpa = processor.run(empty_csv)
        assert top_ctr.empty
        assert top_cpa.empty

    def test_empty_csv_exit_code_is_0(self, empty_csv, tmp_path):
        result = subprocess.run(
            [sys.executable, "aggregator.py",
             "--input", empty_csv, "--output", str(tmp_path)],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0

    def test_empty_csv_warning_on_stderr(self, empty_csv, tmp_path):
        result = subprocess.run(
            [sys.executable, "aggregator.py",
             "--input", empty_csv, "--output", str(tmp_path)],
            capture_output=True,
            text=True,
        )
        assert "warning" in result.stderr.lower()

    def test_empty_csv_output_files_are_written(self, empty_csv, tmp_path):
        subprocess.run(
            [sys.executable, "aggregator.py",
             "--input", empty_csv, "--output", str(tmp_path)],
            capture_output=True,
        )
        assert (tmp_path / "top10_ctr.csv").is_file()
        assert (tmp_path / "top10_cpa.csv").is_file()
