from pydantic import BaseModel


class CodePatch(BaseModel):
    unified_diff: str
    files_modified: list[str]
    description: str
