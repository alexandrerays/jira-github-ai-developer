import pytest

from apps.worker.patch_validator import PatchValidationError, PatchValidator

VALID_PATCH = """\
--- a/app/customers.py
+++ b/app/customers.py
@@ -10,3 +10,5 @@ def get_customer(customer_id: int):
     customer = db.get(customer_id)
+    if customer is None:
+        raise HTTPException(status_code=404)
     return customer
"""


@pytest.fixture
def validator():
    return PatchValidator(max_files=8, max_lines=500)


def test_valid_patch(validator):
    files = validator.validate(VALID_PATCH, ["app/customers.py"])
    assert files == ["app/customers.py"]


def test_empty_patch_rejected(validator):
    with pytest.raises(PatchValidationError, match="Empty patch"):
        validator.validate("", [])


def test_absolute_path_rejected(validator):
    patch = "+++ /etc/passwd\n@@ -1 +1 @@\n-root\n+hacked"
    with pytest.raises(PatchValidationError, match="Absolute path"):
        validator.validate(patch, [])


def test_path_traversal_rejected(validator):
    patch = "+++ b/../../../etc/passwd\n@@ -1 +1 @@\n-root\n+hacked"
    with pytest.raises(PatchValidationError, match="Path traversal"):
        validator.validate(patch, [])


def test_blocked_path_rejected(validator):
    patch = "+++ b/.github/workflows/ci.yml\n@@ -1 +1 @@\n-old\n+new"
    with pytest.raises(PatchValidationError, match="Blocked path"):
        validator.validate(patch, [])


def test_file_not_in_plan_rejected(validator):
    files = validator.validate(VALID_PATCH, ["app/customers.py"])
    assert "app/customers.py" in files

    with pytest.raises(PatchValidationError, match="not in approved plan"):
        validator.validate(VALID_PATCH, ["other_file.py"])


def test_too_many_files_rejected():
    validator = PatchValidator(max_files=1, max_lines=500)
    patch = "+++ b/file1.py\n@@ -1 +1 @@\n-a\n+b\n+++ b/file2.py\n@@ -1 +1 @@\n-c\n+d\n"
    with pytest.raises(PatchValidationError, match="modifies 2 files"):
        validator.validate(patch, ["file1.py", "file2.py"])


def test_too_many_lines_rejected():
    validator = PatchValidator(max_files=8, max_lines=5)
    patch = "+++ b/file.py\n" + "\n".join([f"+line{i}" for i in range(10)])
    with pytest.raises(PatchValidationError, match="lines"):
        validator.validate(patch, ["file.py"])


def test_deleted_blocked_file_rejected(validator):
    patch = (
        "diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml\n"
        "deleted file mode 100644\n"
        "--- a/.github/workflows/ci.yml\n"
        "+++ /dev/null\n"
        "@@ -1,2 +0,0 @@\n"
        "-name: CI\n"
        "-on: push\n"
    )
    with pytest.raises(PatchValidationError, match="Blocked path"):
        validator.validate(patch, [])


def test_deleted_file_not_in_plan_rejected(validator):
    patch = "--- a/app/billing.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-x = 1\n"
    with pytest.raises(PatchValidationError, match="not in approved plan"):
        validator.validate(patch, ["app/customers.py"])


def test_deleted_file_in_plan_allowed(validator):
    patch = "--- a/app/legacy.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-x = 1\n"
    assert validator.validate(patch, ["app/legacy.py"]) == ["app/legacy.py"]


def test_renamed_blocked_file_rejected(validator):
    patch = (
        "diff --git a/.env b/config.txt\n"
        "similarity index 100%\n"
        "rename from .env\n"
        "rename to config.txt\n"
    )
    with pytest.raises(PatchValidationError, match="Blocked path"):
        validator.validate(patch, [])


def test_removed_line_starting_with_dashes_is_not_a_path(validator):
    patch = (
        "--- a/app/queries.py\n+++ b/app/queries.py\n@@ -1,2 +1 @@\n--- old comment\n SELECT 1\n"
    )
    assert validator.validate(patch, ["app/queries.py"]) == ["app/queries.py"]


def test_header_with_timestamp_still_checks_blocked_path(validator):
    # git apply accepts a tab and timestamp after the path and edits .env
    patch = (
        "--- a/.env\t2024-01-01 00:00:00\n"
        "+++ b/.env\t2024-01-01 00:00:00\n"
        "@@ -1 +1 @@\n"
        "-X=1\n"
        "+X=2\n"
    )
    with pytest.raises(PatchValidationError, match="Blocked path: .env"):
        validator.validate(patch, [])


def test_quoted_header_path_still_checks_blocked_path(validator):
    # git apply accepts C-quoted paths and edits .env
    patch = '--- "a/.env"\n+++ "b/.env"\n@@ -1 +1 @@\n-X=1\n+X=2\n'
    with pytest.raises(PatchValidationError, match="Blocked path: .env"):
        validator.validate(patch, [])


def test_quoted_path_with_escapes_is_unquoted(validator):
    patch = '--- "a/docs/caf\\303\\251 \\"menu\\".md"\n+++ "b/docs/caf\\303\\251 \\"menu\\".md"\n'
    assert validator.validate(patch, []) == ['docs/café "menu".md']


def test_quoted_rename_of_blocked_file_rejected(validator):
    patch = (
        'diff --git "a/.env" b/config.txt\n'
        "similarity index 100%\n"
        'rename from ".env"\n'
        "rename to config.txt\n"
    )
    with pytest.raises(PatchValidationError, match="Blocked path"):
        validator.validate(patch, [])


def test_doubled_slash_in_blocked_directory_rejected(validator):
    # git apply writes b/.github//workflows/ci.yml to .github/workflows/ci.yml
    patch = "+++ b/.github//workflows/ci.yml\n@@ -1 +1 @@\n-old\n+new"
    with pytest.raises(PatchValidationError, match="Blocked path"):
        validator.validate(patch, [])
