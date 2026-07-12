def evaluate_patch(patch_content: str, expected_files: list[str]) -> dict:
    modified_files = []
    for line in patch_content.splitlines():
        if line.startswith("+++ b/"):
            modified_files.append(line[6:])

    unexpected = [f for f in modified_files if f not in expected_files]

    return {
        "valid": len(unexpected) == 0,
        "modified_files": modified_files,
        "unexpected_files": unexpected,
        "line_count": len(patch_content.splitlines()),
    }
