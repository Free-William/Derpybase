"""Intake contract for the library-circulation pack."""
import sys
from pathlib import Path


def open_scans(source):
    """Return the usual open_typed result. Check holds before running the report."""
    data_io = str(Path(__file__).resolve().parents[1] / "data-io")
    sys.path.insert(0, data_io)
    try:
        import readers
    finally:
        sys.path.remove(data_io)
    return readers.open_typed(source, types=dict.fromkeys(("loan", "copy", "kind", "day", "due"), "string"),
                              keep_empty_text=True)
