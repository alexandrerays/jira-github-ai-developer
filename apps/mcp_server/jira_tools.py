from fastapi import APIRouter

router = APIRouter()


@router.get("/issue/{issue_key}")
async def get_issue(issue_key: str) -> dict[str, str]:
    return {"status": "not_implemented", "issue_key": issue_key}
