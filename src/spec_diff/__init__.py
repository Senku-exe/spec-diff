"""spec-diff: Deterministic CSV/TSV scientific dataset diff & drift checker."""

from .core import ColumnDrift, DiffError, DiffReport, compare_tables, load_table

__all__ = [
    "ColumnDrift",
    "DiffError",
    "DiffReport",
    "compare_tables",
    "load_table",
]
__version__ = "0.5.0"
