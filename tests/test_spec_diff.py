"""Unit tests for spec-diff."""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from spec_diff.cli import main
from spec_diff.core import DiffError, compare_tables, load_table

EXAMPLES = ROOT / "examples"


class TestSpecDiff(unittest.TestCase):
    def test_exact_match_passes(self) -> None:
        cols, rows = load_table(EXAMPLES / "baseline.csv")
        report = compare_tables(cols, rows, cols, rows)
        self.assertFalse(report.drifted)
        self.assertEqual(report.added_columns, ())
        self.assertEqual(report.removed_columns, ())

    def test_drift_detection_and_tolerance(self) -> None:
        b_cols, b_rows = load_table(EXAMPLES / "baseline.csv")
        c_cols, c_rows = load_table(EXAMPLES / "drifted.csv")
        strict = compare_tables(b_cols, b_rows, c_cols, c_rows, atol=1e-4, rtol=1e-4)
        self.assertTrue(strict.drifted)
        relaxed = compare_tables(b_cols, b_rows, c_cols, c_rows, atol=0.05, rtol=0.05)
        self.assertFalse(relaxed.drifted)

    def test_cli_formats_and_exit_codes(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["compare", str(EXAMPLES / "baseline.csv"), str(EXAMPLES / "drifted.csv"), "--format", "json"]), 1)
        payload = json.loads(out.getvalue())
        self.assertTrue(payload["drifted"])

        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["compare", str(EXAMPLES / "baseline.csv"), str(EXAMPLES / "baseline.csv"), "--format", "markdown"]), 0)
        self.assertIn("### spec-diff: MATCH", out.getvalue())

    def test_missing_file_raises(self) -> None:
        with self.assertRaises(DiffError):
            load_table(EXAMPLES / "does_not_exist.csv")

    def test_schema_command(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["schema", str(EXAMPLES / "baseline.csv"), str(EXAMPLES / "drifted.csv")]), 0)
        self.assertIn("schema matches", out.getvalue())
        out_j = io.StringIO()
        with redirect_stdout(out_j):
            self.assertEqual(main(["schema", str(EXAMPLES / "baseline.csv"), str(EXAMPLES / "drifted.csv"), "--format", "json"]), 0)
        self.assertTrue(json.loads(out_j.getvalue())["match"])

    def test_stats_command(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["stats", str(EXAMPLES / "baseline.csv")]), 0)
        self.assertIn("intensity: n=4", out.getvalue())
        self.assertIn("label: non-numeric", out.getvalue())
        out_j = io.StringIO()
        with redirect_stdout(out_j):
            self.assertEqual(main(["stats", str(EXAMPLES / "baseline.csv"), "--format", "json"]), 0)
        data = json.loads(out_j.getvalue())
        self.assertTrue(data["columns"]["intensity"]["numeric"])

    def test_ignore_column_flag(self) -> None:
        with redirect_stdout(io.StringIO()):
            self.assertEqual(
                main(
                    [
                        "compare",
                        str(EXAMPLES / "baseline.csv"),
                        str(EXAMPLES / "drifted.csv"),
                        "--ignore-column",
                        "intensity",
                    ]
                ),
                0,
            )

    def test_key_row_alignment(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            rev = Path(tmp) / "reversed.csv"
            lines = (EXAMPLES / "baseline.csv").read_text(encoding="utf-8").splitlines()
            rev.write_text("\n".join([lines[0]] + list(reversed(lines[1:]))) + "\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["compare", str(EXAMPLES / "baseline.csv"), str(rev)]), 1)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(
                    main(["compare", str(EXAMPLES / "baseline.csv"), str(rev), "--key", "wavelength_nm"]),
                    0,
                )

    def test_row_count_command(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["row-count", str(EXAMPLES / "baseline.csv")]), 0)
        self.assertEqual(out.getvalue().strip(), "4")

    def test_has_column_command(self) -> None:
        self.assertEqual(main(["has-column", str(EXAMPLES / "baseline.csv"), "intensity"]), 0)
        self.assertEqual(main(["has-column", str(EXAMPLES / "baseline.csv"), "missing_col"]), 1)

    def test_col_count_command(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["col-count", str(EXAMPLES / "baseline.csv")]), 0)
        self.assertEqual(out.getvalue().strip(), "3")

    def test_version_flag(self) -> None:
        out = io.StringIO()
        with self.assertRaises(SystemExit) as ctx, redirect_stdout(out):
            main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("spec-diff", out.getvalue())

    def test_sample_command(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["sample", str(EXAMPLES / "baseline.csv"), "--step", "2"]), 0)
        self.assertEqual(len(out.getvalue().strip().splitlines()), 2)

    def test_columns_command(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["columns", str(EXAMPLES / "baseline.csv")]), 0)
        self.assertEqual(out.getvalue().strip().splitlines(), ["wavelength_nm", "intensity", "label"])
        out_j = io.StringIO()
        with redirect_stdout(out_j):
            self.assertEqual(main(["columns", str(EXAMPLES / "baseline.csv"), "--format", "json"]), 0)
        self.assertEqual(json.loads(out_j.getvalue()), ["wavelength_nm", "intensity", "label"])

    def test_head_command(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["head", str(EXAMPLES / "baseline.csv"), "-n", "2"]), 0)
        lines = out.getvalue().strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[0])["wavelength_nm"], "400")

    def test_tail_command(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["tail", str(EXAMPLES / "baseline.csv"), "-n", "2"]), 0)
        lines = out.getvalue().strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[-1])["wavelength_nm"], "550")

    def test_count_unique_command(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["count-unique", str(EXAMPLES / "baseline.csv"), "label"]), 0)
        self.assertEqual(out.getvalue().strip(), "4")

    def test_has_column_command(self) -> None:
        self.assertEqual(main(["has-column", str(EXAMPLES / "baseline.csv"), "intensity"]), 0)
        self.assertEqual(main(["has-column", str(EXAMPLES / "baseline.csv"), "missing_col"]), 1)

    def test_col_count_command(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["col-count", str(EXAMPLES / "baseline.csv")]), 0)
        self.assertEqual(out.getvalue().strip(), "3")

    def test_version_flag(self) -> None:
        out = io.StringIO()
        with self.assertRaises(SystemExit) as ctx, redirect_stdout(out):
            main(["--version"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("spec-diff", out.getvalue())

    def test_sample_command(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["sample", str(EXAMPLES / "baseline.csv"), "--step", "2"]), 0)
        self.assertEqual(len(out.getvalue().strip().splitlines()), 2)


if __name__ == "__main__":
    unittest.main()
