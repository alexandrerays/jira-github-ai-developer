from fastapi import APIRouter

router = APIRouter()


@router.get("/repository/{owner}/{repo}")
async def get_repository(owner: str, repo: str) -> dict[str, str]:
    return {"status": "not_implemented", "repository": f"{owner}/{repo}"}
