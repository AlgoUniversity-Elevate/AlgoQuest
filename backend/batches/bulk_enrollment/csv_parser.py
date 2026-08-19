"""
CSV Parser — batches/bulk_enrollment/csv_parser.py

Responsibility: File-level validation and raw CSV parsing only.
- Zero database calls.
- Zero business-logic decisions.
- Yields plain dicts of string values ready for the validator.
"""

import csv
import io

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
REQUIRED_COLUMNS = {"user", "batch", "assigned_by"}
OPTIONAL_COLUMNS = {"notes"}


class CSVParseError(Exception):
    """Raised when the uploaded file cannot be parsed as a valid CSV."""


def parse_csv(uploaded_file):
    """
    Validate and parse an uploaded CSV file for bulk enrollment.

    Args:
        uploaded_file: A Django InMemoryUploadedFile / TemporaryUploadedFile.

    Returns:
        list[dict]: Each dict has keys:
            row_num (int), user (str), batch (str), assigned_by (str), notes (str)
            All string values have leading/trailing whitespace stripped.

    Raises:
        CSVParseError: with a human-readable message on any file-level problem.
    """
    _validate_file(uploaded_file)

    try:
        raw_bytes = uploaded_file.read()
        text = raw_bytes.decode("utf-8-sig")  # utf-8-sig handles Excel BOM silently
    except UnicodeDecodeError:
        raise CSVParseError(
            "The file could not be decoded as UTF-8. "
            "Please save the CSV with UTF-8 encoding and try again."
        )

    if not text.strip():
        raise CSVParseError("The uploaded file is empty.")

    reader = csv.DictReader(io.StringIO(text))

    # Normalise header names (strip whitespace, lowercase for comparison)
    if reader.fieldnames is None:
        raise CSVParseError("The file has no header row.")

    normalised_headers = {h.strip().lower() for h in reader.fieldnames if h}

    missing = REQUIRED_COLUMNS - normalised_headers
    if missing:
        raise CSVParseError(
            f"Missing required column(s): {', '.join(sorted(missing))}. "
            f"Expected: user, batch, assigned_by (notes is optional)."
        )

    rows = []
    for idx, raw_row in enumerate(reader, start=2):  # row 1 is the header
        # Normalise keys to lowercase stripped strings
        row = {k.strip().lower(): (v or "").strip() for k, v in raw_row.items() if k}
        rows.append(
            {
                "row_num": idx - 1,  # 1-based data row number (header = 0)
                "user": row.get("user", ""),
                "batch": row.get("batch", ""),
                "assigned_by": row.get("assigned_by", ""),
                "notes": row.get("notes", ""),
            }
        )

    if not rows:
        raise CSVParseError("The CSV file contains no data rows (only a header).")

    return rows


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _validate_file(uploaded_file):
    """Run file-level checks before attempting to read content."""
    name = getattr(uploaded_file, "name", "") or ""
    if not name.lower().endswith(".csv"):
        raise CSVParseError(
            "Invalid file type. Only .csv files are accepted. "
            "Excel files (.xlsx, .xls) are not supported."
        )

    size = getattr(uploaded_file, "size", None)
    if size is None:
        # Fall back: seek to end to get size
        uploaded_file.seek(0, 2)
        size = uploaded_file.tell()
        uploaded_file.seek(0)

    if size == 0:
        raise CSVParseError("The uploaded file is empty.")

    if size > MAX_FILE_SIZE_BYTES:
        mb = size / (1024 * 1024)
        raise CSVParseError(
            f"File too large ({mb:.1f} MB). Maximum allowed size is 10 MB."
        )
