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
    patch = (
        "+++ b/file1.py\n@@ -1 +1 @@\n-a\n+b\n"
        "+++ b/file2.py\n@@ -1 +1 @@\n-c\n+d\n"
    )
    with pytest.raises(PatchValidationError, match="modifies 2 files"):
        validator.validate(patch, ["file1.py", "file2.py"])


def test_too_many_lines_rejected():
    validator = PatchValidator(max_files=8, max_lines=5)
    patch = "+++ b/file.py\n" + "\n".join([f"+line{i}" for i in range(10)])
    with pytest.raises(PatchValidationError, match="lines"):
        validator.validate(patch, ["file.py"])
