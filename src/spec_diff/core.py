"""Core CSV/TSV loading and numeric drift comparison engine."""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class DiffError(ValueError):
    """Raised when a dataset file cannot be parsed or compared."""


@dataclass(frozen=True)
class ColumnDrift:
    """Numeric comparison metrics for a single column across two datasets."""

    name: str
    numeric: bool
    compared_rows: int
    mismatched_rows: int
    max_abs_diff: float | None
    rmse: float | None
    baseline_mean: float | None
    candidate_mean: float | None
    drifted: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "numeric": self.numeric,
            "compared_rows": self.compared_rows,
            "mismatched_rows": self.mismatched_rows,
            "max_abs_diff": self.max_abs_diff,
            "rmse": self.rmse,
            "baseline_mean": self.baseline_mean,
            "candidate_mean": self.candidate_mean,
            "drifted": self.drifted,
        }


@dataclass(frozen=True)
class DiffReport:
    """Full comparison outcome between baseline and candidate tabular datasets."""

    baseline_rows: int
    candidate_rows: int
    added_columns: tuple[str, ...]
    removed_columns: tuple[str, ...]
    columns: tuple[ColumnDrift, ...]
    drifted: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "baseline_rows": self.baseline_rows,
            "candidate_rows": self.candidate_rows,
            "added_columns": list(self.added_columns),
            "removed_columns": list(self.removed_columns),
            "columns": [c.to_dict() for c in self.columns],
            "drifted": self.drifted,
        }


def detect_delimiter(path: Path, delimiter: str | None = None) -> str:
    if delimiter:
        return delimiter
    if path.suffix.lower() == ".tsv":
        return "\t"
    return ","


def load_table(path: str | Path, *, delimiter: str | None = None) -> tuple[list[str], list[dict[str, str]]]:
    """Load a CSV or TSV file into ordered column names and row dicts."""
    file_path = Path(path)
    if not file_path.exists():
        raise DiffError(f"Dataset file not found: {file_path}")
    delim = detect_delimiter(file_path, delimiter)
    with file_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=delim)
        if not reader.fieldnames:
            raise DiffError(f"{file_path}: missing header row.")
        columns = list(reader.fieldnames)
        rows = [dict(row) for row in reader]
    return columns, rows


def _try_float(value: str | None) -> float | None:
    if value is None:
        return None
    text = value.strip()
    if text == "":
        return None
    try:
        num = float(text)
    except ValueError:
        return None
    return num if math.isfinite(num) else None


def compare_tables(
    base_cols: list[str],
    base_rows: list[dict[str, str]],
    cand_cols: list[str],
    cand_rows: list[dict[str, str]],
    *,
    atol: float = 1e-6,
    rtol: float = 1e-5,
) -> DiffReport:
    """Compare two tabular datasets with numeric absolute/relative tolerances."""
    if atol < 0 or rtol < 0:
        raise DiffError("atol and rtol must be non-negative.")

    base_set = set(base_cols)
    cand_set = set(cand_cols)
    added = tuple(sorted(cand_set - base_set))
    removed = tuple(sorted(base_set - cand_set))
    common = [c for c in base_cols if c in cand_set]

    n_rows = min(len(base_rows), len(cand_rows))
    row_count_mismatch = len(base_rows) != len(cand_rows)
    col_reports: list[ColumnDrift] = []

    for col in common:
        base_nums = [_try_float(base_rows[i].get(col)) for i in range(n_rows)]
        cand_nums = [_try_float(cand_rows[i].get(col)) for i in range(n_rows)]
        is_numeric = n_rows > 0 and all(v is not None for v in base_nums) and all(v is not None for v in cand_nums)

        if is_numeric:
            diffs: list[float] = []
            mismatched = 0
            b_vals: list[float] = []
            c_vals: list[float] = []
            for b_val, c_val in zip(base_nums, cand_nums):
                assert b_val is not None and c_val is not None
                b_vals.append(b_val)
                c_vals.append(c_val)
                abs_diff = abs(c_val - b_val)
                diffs.append(abs_diff)
                if not math.isclose(c_val, b_val, rel_tol=rtol, abs_tol=atol):
                    mismatched += 1
            max_abs = max(diffs) if diffs else 0.0
            rmse = math.sqrt(sum(d * d for d in diffs) / len(diffs)) if diffs else 0.0
            b_mean = sum(b_vals) / len(b_vals)
            c_mean = sum(c_vals) / len(c_vals)
            col_reports.append(
                ColumnDrift(
                    name=col,
                    numeric=True,
                    compared_rows=n_rows,
                    mismatched_rows=mismatched,
                    max_abs_diff=max_abs,
                    rmse=rmse,
                    baseline_mean=b_mean,
                    candidate_mean=c_mean,
                    drifted=mismatched > 0,
                )
            )
        else:
            mismatched = sum(
                1 for i in range(n_rows) if (base_rows[i].get(col) or "") != (cand_rows[i].get(col) or "")
            )
            col_reports.append(
                ColumnDrift(
                    name=col,
                    numeric=False,
                    compared_rows=n_rows,
                    mismatched_rows=mismatched,
                    max_abs_diff=None,
                    rmse=None,
                    baseline_mean=None,
                    candidate_mean=None,
                    drifted=mismatched > 0,
                )
            )

    drifted = row_count_mismatch or bool(added) or bool(removed) or any(c.drifted for c in col_reports)
    return DiffReport(
        baseline_rows=len(base_rows),
        candidate_rows=len(cand_rows),
        added_columns=added,
        removed_columns=removed,
        columns=tuple(col_reports),
        drifted=drifted,
    )
