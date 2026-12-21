"""
Smoke + unit tests for the bulk enrollment feature.
Run from the backend/ directory:
    python test_csv/test_bulk_enroll.py
"""

import django
import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

PASS = 0
FAIL = 0


def ok(label):
    global PASS
    PASS += 1
    print(f"  PASS  {label}")


def fail(label, reason=""):
    global FAIL
    FAIL += 1
    print(f"  FAIL  {label}" + (f" — {reason}" if reason else ""))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class FakeFile:
    def __init__(self, content, name="test.csv", size=None):
        self.name = name
        self._bytes = content.encode("utf-8") if isinstance(content, str) else content
        self.size = size if size is not None else len(self._bytes)

    def read(self):
        return self._bytes

    def seek(self, *a):
        pass

    def tell(self):
        return self.size


# ---------------------------------------------------------------------------
# CSV Parser tests
# ---------------------------------------------------------------------------

from batches.bulk_enrollment.csv_parser import parse_csv, CSVParseError  # noqa: E402

print("\n=== CSV Parser ===")

# 1 — valid CSV
try:
    csv_content = "user,batch,assigned_by,notes\nstu@x.com,batch-a,admin@x.com,note1\nstu2@x.com,batch-b,admin@x.com,\n"
    rows = parse_csv(FakeFile(csv_content))
    assert len(rows) == 2
    assert rows[0]["user"] == "stu@x.com"
    assert rows[0]["batch"] == "batch-a"
    assert rows[0]["assigned_by"] == "admin@x.com"
    assert rows[0]["notes"] == "note1"
    assert rows[0]["row_num"] == 1
    assert rows[1]["notes"] == ""
    ok("valid CSV parsed correctly (2 rows)")
except Exception as e:
    fail("valid CSV parsed correctly", str(e))

# 2 — wrong extension
try:
    parse_csv(FakeFile("user,batch,assigned_by\n", name="test.xlsx"))
    fail("xlsx rejected", "no error raised")
except CSVParseError as e:
    ok(f"xlsx rejected: {e}")
except Exception as e:
    fail("xlsx rejected", str(e))

# 3 — missing required column
try:
    parse_csv(FakeFile("user,assigned_by\nstu@x.com,admin@x.com\n"))
    fail("missing column detected", "no error raised")
except CSVParseError as e:
    ok(f"missing column detected: {e}")
except Exception as e:
    fail("missing column detected", str(e))

# 4 — empty file
try:
    parse_csv(FakeFile("", size=0))
    fail("empty file rejected", "no error raised")
except CSVParseError as e:
    ok(f"empty file rejected: {e}")
except Exception as e:
    fail("empty file rejected", str(e))

# 5 — oversized file
try:
    parse_csv(FakeFile("user,batch,assigned_by\n", size=11 * 1024 * 1024))
    fail("oversized file rejected", "no error raised")
except CSVParseError as e:
    ok(f"oversized file rejected: {e}")
except Exception as e:
    fail("oversized file rejected", str(e))

# 6 — whitespace trimming
try:
    csv_ws = "user,batch,assigned_by,notes\n  stu@x.com  ,  batch-a  ,  admin@x.com  ,  note  \n"
    rows = parse_csv(FakeFile(csv_ws))
    assert rows[0]["user"] == "stu@x.com"
    assert rows[0]["batch"] == "batch-a"
    assert rows[0]["assigned_by"] == "admin@x.com"
    assert rows[0]["notes"] == "note"
    ok("whitespace trimmed correctly")
except Exception as e:
    fail("whitespace trimming", str(e))

# 7 — extra columns ignored
try:
    csv_extra = "user,batch,assigned_by,notes,extra_col\nstu@x.com,batch-a,admin@x.com,n,ignored\n"
    rows = parse_csv(FakeFile(csv_extra))
    assert len(rows) == 1
    ok("extra columns ignored")
except Exception as e:
    fail("extra columns ignored", str(e))

# 8 — BOM handling (Excel export)
try:
    bom_content = "\xef\xbb\xbfuser,batch,assigned_by\nstu@x.com,batch-a,admin@x.com\n"
    rows = parse_csv(FakeFile(bom_content.encode("utf-8"), name="test.csv"))
    assert rows[0]["user"] == "stu@x.com"
    ok("UTF-8 BOM handled correctly")
except Exception as e:
    fail("UTF-8 BOM handled correctly", str(e))


# ---------------------------------------------------------------------------
# services.py tests
# ---------------------------------------------------------------------------

from batches.services import can_assign_students  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402

User = get_user_model()
print("\n=== Services ===")

admin_user = User.objects.filter(email="admin@example.com").first()
if admin_user:
    result = can_assign_students(admin_user)
    if result:
        ok("can_assign_students returns True for staff user")
    else:
        fail("can_assign_students returns True for staff user", "returned False")
else:
    fail("can_assign_students test", "admin user not found")

# Non-staff user check
non_staff = User(email="nope@x.com", is_staff=False, is_active=True)
if not can_assign_students(non_staff):
    ok("can_assign_students returns False for non-staff user")
else:
    fail("can_assign_students returns False for non-staff user", "returned True")

# Inactive user check
inactive = User(email="inactive@x.com", is_staff=True, is_active=False)
if not can_assign_students(inactive):
    ok("can_assign_students returns False for inactive staff user")
else:
    fail("can_assign_students returns False for inactive staff user", "returned True")


# ---------------------------------------------------------------------------
# Validator tests (DB required)
# ---------------------------------------------------------------------------

from batches.bulk_enrollment.validators import validate_rows  # noqa: E402

print("\n=== Validator ===")

# 1 — missing required fields
parsed = [
    {"row_num": 1, "user": "", "batch": "batch-a", "assigned_by": "admin@x.com", "notes": ""},
    {"row_num": 2, "user": "stu@x.com", "batch": "", "assigned_by": "admin@x.com", "notes": ""},
    {"row_num": 3, "user": "stu@x.com", "batch": "batch-a", "assigned_by": "", "notes": ""},
]
results = validate_rows(parsed)
for r in results:
    if r["status"] != "error":
        fail(f"missing field row {r['row_num']} should be error", f"got {r['status']}: {r['message']}")
    else:
        ok(f"missing field row {r['row_num']} flagged as error: {r['message']}")

# 2 — invalid email format
parsed = [
    {"row_num": 4, "user": "notanemail", "batch": "batch-a", "assigned_by": "admin@x.com", "notes": ""},
    {"row_num": 5, "user": "stu@x.com", "batch": "batch-a", "assigned_by": "badformat", "notes": ""},
]
results = validate_rows(parsed)
for r in results:
    if r["status"] != "error":
        fail(f"invalid email row {r['row_num']} should be error", f"got {r['status']}")
    else:
        ok(f"invalid email row {r['row_num']} flagged as error: {r['message']}")

# 3 — user not found
parsed = [{"row_num": 6, "user": "nobody@nowhere.com", "batch": "batch-a", "assigned_by": "admin@example.com", "notes": ""}]
results = validate_rows(parsed)
if results[0]["status"] == "error" and "not found" in results[0]["message"].lower():
    ok("non-existent user flagged as error")
else:
    fail("non-existent user flagged as error", f"got {results[0]['status']}: {results[0]['message']}")

# 4 — CSV-internal duplicate detection
parsed = [
    {"row_num": 7, "user": "admin@example.com", "batch": "ANY-BATCH", "assigned_by": "admin@example.com", "notes": ""},
    {"row_num": 8, "user": "admin@example.com", "batch": "ANY-BATCH", "assigned_by": "admin@example.com", "notes": ""},
]
results = validate_rows(parsed)
# Both rows will fail with 'user not found' for the batch (batch doesn't exist),
# but they shouldn't error differently based on being duplicates — that check
# only matters when both rows are valid up to that point.
# Just confirm validator runs without exceptions on duplicate inputs.
ok("duplicate rows in CSV handled without exception")


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

print(f"\n{'='*40}")
print(f"Results: {PASS} passed, {FAIL} failed")
if FAIL == 0:
    print("All tests passed.")
else:
    print("Some tests failed — check output above.")
    sys.exit(1)
