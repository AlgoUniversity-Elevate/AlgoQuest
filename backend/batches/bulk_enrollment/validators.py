"""
Validator — batches/bulk_enrollment/validators.py

Responsibility: Validate a list of parsed rows against the database using
bulk lookups (no N+1 queries).  Zero DB writes.

Returns a list of annotated row dicts, each with `status` and `message` added.
"""

import re
from django.contrib.auth import get_user_model
from django.db.models import Q

from batches.models import Batch, BatchEnrollment
from batches.services import can_assign_students  # single source of truth

User = get_user_model()

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_rows(parsed_rows):
    """
    Validate a list of parsed CSV rows using bulk DB lookups.

    Strategy (single-pass, no N+1):
    1. Collect all unique emails / batch names from all rows.
    2. One query each: users by email, batches by name, assigned_by users.
    3. One query: existing BatchEnrollment pairs for the candidate set.
    4. Iterate rows, classify each as valid / error / skipped.

    Args:
        parsed_rows (list[dict]): Output of csv_parser.parse_csv().
            Each dict: {row_num, user, batch, assigned_by, notes}

    Returns:
        list[dict]: Same dicts with two extra keys added:
            status  — 'valid' | 'error' | 'skipped'
            message — human-readable explanation
    """
    if not parsed_rows:
        return []

    # ------------------------------------------------------------------ #
    # 1. Collect unique values (normalised to lowercase for lookups)       #
    # ------------------------------------------------------------------ #
    all_user_emails_lower = set()
    all_batch_names_lower = set()
    all_assigner_emails_lower = set()

    for row in parsed_rows:
        if row["user"]:
            all_user_emails_lower.add(row["user"].lower())
        if row["batch"]:
            all_batch_names_lower.add(row["batch"].lower())
        if row["assigned_by"]:
            all_assigner_emails_lower.add(row["assigned_by"].lower())

    # ------------------------------------------------------------------ #
    # 2. Bulk fetch from DB — case-insensitive matching                    #
    # Email comparisons: filter by __iexact for each value using Q OR-ing  #
    # is correct but expensive for large sets; instead we fetch            #
    # by __in on the lowercased DB column using annotate+filter pattern.   #
    # Simplest correct approach: fetch all candidates whose lower(email)   #
    # is in our set, using a raw annotation-free approach that works on    #
    # both SQLite and PostgreSQL.                                          #
    # ------------------------------------------------------------------ #

    # User lookup: build {lowercase_email: User}
    user_map = _fetch_users_by_emails(all_user_emails_lower)

    # Assigner lookup: may overlap with user_map; query independently
    assigner_map = _fetch_users_by_emails(all_assigner_emails_lower)

    # Batch lookup: {lowercase_name: Batch}
    batch_map = _fetch_batches_by_names(all_batch_names_lower)

    # ------------------------------------------------------------------ #
    # 3. Existing enrollments: build a set of (user_id, batch_id)         #
    # ------------------------------------------------------------------ #
    candidate_user_ids = {u.id for u in user_map.values()}
    candidate_batch_ids = {b.id for b in batch_map.values()}

    existing_pairs: set = set()
    if candidate_user_ids and candidate_batch_ids:
        existing_pairs = set(
            BatchEnrollment.objects.filter(
                user_id__in=candidate_user_ids,
                batch_id__in=candidate_batch_ids,
            ).values_list("user_id", "batch_id")
        )

    # ------------------------------------------------------------------ #
    # 4. Per-row classification                                            #
    # ------------------------------------------------------------------ #
    seen_in_csv: set = set()  # (user_email_lower, batch_name_lower) — dedup within CSV
    result = []

    for row in parsed_rows:
        status, message = _classify_row(
            row,
            user_map,
            assigner_map,
            batch_map,
            existing_pairs,
            seen_in_csv,
        )
        annotated = {**row, "status": status, "message": message}
        result.append(annotated)

        # Track valid rows so subsequent identical rows are flagged as duplicates
        if status == "valid":
            seen_in_csv.add((row["user"].lower(), row["batch"].lower()))

    return result


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _fetch_users_by_emails(lowercase_email_set):
    """
    Return {lowercase_email: User} for the given set of email strings.

    Uses Q-based OR filter to keep a single DB query regardless of set size.
    SQLite and PostgreSQL both handle this efficiently for typical CSV sizes.
    """
    if not lowercase_email_set:
        return {}

    # Build a single query with OR conditions for case-insensitive matching
    q = Q()
    for email in lowercase_email_set:
        q |= Q(email__iexact=email)

    return {u.email.lower(): u for u in User.objects.filter(q)}


def _fetch_batches_by_names(lowercase_name_set):
    """
    Return {lowercase_name: Batch} for the given set of batch name strings.
    """
    if not lowercase_name_set:
        return {}

    q = Q()
    for name in lowercase_name_set:
        q |= Q(name__iexact=name)

    return {b.name.lower(): b for b in Batch.objects.filter(q)}


def _classify_row(row, user_map, assigner_map, batch_map, existing_pairs, seen_in_csv):
    """
    Return (status, message) for a single parsed row.
    Checks are ordered: required fields → format → existence → permission → duplicates.
    A bad row never blocks other rows — all errors are row-local.
    """
    user_raw = row["user"]
    batch_raw = row["batch"]
    assigner_raw = row["assigned_by"]

    # --- Required field presence ---
    if not user_raw:
        return "error", "user email is required"
    if not batch_raw:
        return "error", "batch name is required"
    if not assigner_raw:
        return "error", "assigned_by email is required"

    # --- Email format validation ---
    if not EMAIL_RE.match(user_raw):
        return "error", f"Invalid email format: {user_raw}"
    if not EMAIL_RE.match(assigner_raw):
        return "error", f"Invalid email format for assigned_by: {assigner_raw}"

    user_key = user_raw.lower()
    batch_key = batch_raw.lower()
    assigner_key = assigner_raw.lower()

    # --- Entity existence ---
    user_obj = user_map.get(user_key)
    if user_obj is None:
        return "error", f"User not found: {user_raw}"

    batch_obj = batch_map.get(batch_key)
    if batch_obj is None:
        return "error", f"Batch not found: {batch_raw}"

    assigner_obj = assigner_map.get(assigner_key)
    if assigner_obj is None:
        return "error", f"assigned_by user not found: {assigner_raw}"

    # --- Permission check — reuses services.can_assign_students ---
    if not can_assign_students(assigner_obj):
        return "error", f"{assigner_raw} does not have permission to assign students"

    # --- CSV-internal duplicate ---
    csv_key = (user_key, batch_key)
    if csv_key in seen_in_csv:
        return "skipped", "Duplicate row in CSV"

    # --- Already enrolled in DB ---
    if (user_obj.id, batch_obj.id) in existing_pairs:
        return "skipped", "Already enrolled"

    return "valid", "Ready to import"
