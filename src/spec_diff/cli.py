"""Command-line interface for spec-diff."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from . import __version__
from .core import DiffError, compare_tables, load_table
from .formatters import format_json, format_markdown, format_table


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="spec-diff",
        description="Zero-dependency deterministic CSV/TSV scientific dataset diff & drift checker.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    cmp_p = sub.add_parser("compare", help="Compare baseline and candidate CSV/TSV files.")
    cmp_p.add_argument("baseline", help="Path to baseline CSV/TSV file.")
    cmp_p.add_argument("candidate", help="Path to candidate CSV/TSV file.")
    cmp_p.add_argument("--atol", type=float, default=1e-6, help="Absolute numeric tolerance (default: 1e-6).")
    cmp_p.add_argument("--rtol", type=float, default=1e-5, help="Relative numeric tolerance (default: 1e-5).")
    cmp_p.add_argument("--delimiter", default=None, help="Explicit column delimiter override.")
    cmp_p.add_argument("--ignore-column", action="append", default=[], help="Ignore specific column name(s).")
    cmp_p.add_argument("--key", default=None, help="Column name to align/sort rows by before comparing.")
    cmp_p.add_argument("--format", choices=("table", "markdown", "json"), default="table", help="Output format.")

    sch_p = sub.add_parser("schema", help="Compare only column headers (schema drift) between two datasets.")
    sch_p.add_argument("baseline", help="Path to baseline CSV/TSV file.")
    sch_p.add_argument("candidate", help="Path to candidate CSV/TSV file.")
    sch_p.add_argument("--delimiter", default=None, help="Explicit column delimiter override.")
    sch_p.add_argument("--format", choices=("text", "json"), default="text", help="Output format.")

    st_p = sub.add_parser("stats", help="Print numeric summary stats (count, min, max, mean) per column.")
    st_p.add_argument("dataset", help="Path to CSV/TSV file.")
    st_p.add_argument("--delimiter", default=None, help="Explicit column delimiter override.")
    st_p.add_argument("--format", choices=("text", "json"), default="text", help="Output format.")

    rc_p = sub.add_parser("row-count", help="Print the number of data rows in a CSV/TSV dataset.")
    rc_p.add_argument("dataset", help="Path to CSV/TSV file.")
    rc_p.add_argument("--delimiter", default=None, help="Explicit column delimiter override.")

    col_p = sub.add_parser("columns", help="List column names in a CSV/TSV dataset.")
    col_p.add_argument("dataset", help="Path to CSV/TSV file.")
    col_p.add_argument("--delimiter", default=None, help="Explicit column delimiter override.")
    col_p.add_argument("--format", choices=("text", "json"), default="text", help="Output format.")

    head_p = sub.add_parser("head", help="Print the first N rows of a CSV/TSV dataset as JSON lines.")
    head_p.add_argument("dataset", help="Path to CSV/TSV file.")
    head_p.add_argument("-n", "--rows", type=int, default=5, help="Number of leading rows.")
    head_p.add_argument("--delimiter", default=None, help="Explicit column delimiter override.")

    tail_p = sub.add_parser("tail", help="Print the last N rows of a CSV/TSV dataset as JSON lines.")
    tail_p.add_argument("dataset", help="Path to CSV/TSV file.")
    tail_p.add_argument("-n", "--rows", type=int, default=5, help="Number of trailing rows.")
    tail_p.add_argument("--delimiter", default=None, help="Explicit column delimiter override.")

    uniq_p = sub.add_parser("count-unique", help="Count unique values in a column.")
    uniq_p.add_argument("dataset", help="Path to CSV/TSV file.")
    uniq_p.add_argument("column", help="Column name to count unique values for.")
    uniq_p.add_argument("--delimiter", default=None, help="Explicit column delimiter override.")

    hc_p = sub.add_parser("has-column", help="Exit 0 if a column exists in a CSV/TSV dataset, else 1.")
    hc_p.add_argument("dataset", help="Path to CSV/TSV file.")
    hc_p.add_argument("column", help="Column name to check.")
    hc_p.add_argument("--delimiter", default=None, help="Explicit column delimiter override.")

    cc_p = sub.add_parser("col-count", help="Print the number of columns in a CSV/TSV dataset.")
    cc_p.add_argument("dataset", help="Path to CSV/TSV file.")
    cc_p.add_argument("--delimiter", default=None, help="Explicit column delimiter override.")

    smp_p = sub.add_parser("sample", help="Emit every Kth row of a CSV/TSV dataset as JSON lines.")
    smp_p.add_argument("dataset", help="Path to CSV/TSV file.")
    smp_p.add_argument("--step", type=int, default=2, help="Sampling stride (default: 2).")
    smp_p.add_argument("--delimiter", default=None, help="Explicit column delimiter override.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "compare":
            b_cols, b_rows = load_table(args.baseline, delimiter=args.delimiter)
            c_cols, c_rows = load_table(args.candidate, delimiter=args.delimiter)
            ignored = set(args.ignore_column)
            if ignored:
                b_cols = [c for c in b_cols if c not in ignored]
                c_cols = [c for c in c_cols if c not in ignored]
            if args.key:
                if args.key not in b_cols or args.key not in c_cols:
                    raise DiffError(f"Key column {args.key!r} must exist in both datasets.")
                b_rows = sorted(b_rows, key=lambda r: str(r.get(args.key, "")))
                c_rows = sorted(c_rows, key=lambda r: str(r.get(args.key, "")))
            report = compare_tables(b_cols, b_rows, c_cols, c_rows, atol=args.atol, rtol=args.rtol)
            if args.format == "markdown":
                print(format_markdown(report))
            elif args.format == "json":
                print(format_json(report))
            else:
                print(format_table(report))
            return 1 if report.drifted else 0

        if args.command == "schema":
            b_cols, _ = load_table(args.baseline, delimiter=args.delimiter)
            c_cols, _ = load_table(args.candidate, delimiter=args.delimiter)
            added = sorted(set(c_cols) - set(b_cols))
            removed = sorted(set(b_cols) - set(c_cols))
            if not added and not removed:
                if args.format == "json":
                    print(json.dumps({"match": True, "added": [], "removed": [], "columns": len(b_cols)}, indent=2))
                else:
                    print(f"OK: schema matches ({len(b_cols)} columns).")
                return 0
            if args.format == "json":
                print(json.dumps({"match": False, "added": added, "removed": removed}, indent=2))
            else:
                for col in removed:
                    print(f"- {col} (removed)")
                for col in added:
                    print(f"+ {col} (added)")
            return 1

        if args.command == "stats":
            cols, rows = load_table(args.dataset, delimiter=args.delimiter)
            col_stats: dict[str, object] = {}
            for col in cols:
                vals = []
                for row in rows:
                    try:
                        vals.append(float((row.get(col) or "").strip()))
                    except ValueError:
                        vals = []
                        break
                if vals:
                    col_stats[col] = {
                        "numeric": True,
                        "count": len(vals),
                        "min": min(vals),
                        "max": max(vals),
                        "mean": sum(vals) / len(vals),
                    }
                else:
                    col_stats[col] = {"numeric": False, "count": len(rows)}
            if args.format == "json":
                print(json.dumps({"dataset": args.dataset, "rows": len(rows), "columns": col_stats}, indent=2, sort_keys=True))
            else:
                print(f"spec-diff stats: {args.dataset} ({len(rows)} rows, {len(cols)} columns)")
                for col, info in col_stats.items():
                    if info["numeric"]:  # type: ignore[index]
                        print(f"  {col}: n={info['count']} min={info['min']:.6g} max={info['max']:.6g} mean={info['mean']:.6g}")  # type: ignore[index]
                    else:
                        print(f"  {col}: non-numeric ({info['count']} rows)")  # type: ignore[index]
            return 0

        if args.command == "row-count":
            _, rows = load_table(args.dataset, delimiter=args.delimiter)
            print(len(rows))
            return 0

        if args.command == "columns":
            cols, _ = load_table(args.dataset, delimiter=args.delimiter)
            if args.format == "json":
                print(json.dumps(cols, indent=2))
            else:
                for col in cols:
                    print(col)
            return 0

        if args.command == "head":
            _, rows = load_table(args.dataset, delimiter=args.delimiter)
            n = max(0, args.rows)
            for row in rows[:n]:
                print(json.dumps(row, sort_keys=True))
            return 0

        if args.command == "tail":
            _, rows = load_table(args.dataset, delimiter=args.delimiter)
            n = max(0, args.rows)
            for row in (rows[-n:] if n else []):
                print(json.dumps(row, sort_keys=True))
            return 0

        if args.command == "count-unique":
            cols, rows = load_table(args.dataset, delimiter=args.delimiter)
            if args.column not in cols:
                raise DiffError(f"Column {args.column!r} not found.")
            print(len({r.get(args.column, "") for r in rows}))
            return 0

        if args.command == "has-column":
            cols, _ = load_table(args.dataset, delimiter=args.delimiter)
            return 0 if args.column in cols else 1

        if args.command == "col-count":
            cols, _ = load_table(args.dataset, delimiter=args.delimiter)
            print(len(cols))
            return 0

        if args.command == "sample":
            _, rows = load_table(args.dataset, delimiter=args.delimiter)
            step = max(1, args.step)
            for row in rows[::step]:
                print(json.dumps(row, sort_keys=True))
            return 0
    except DiffError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2
