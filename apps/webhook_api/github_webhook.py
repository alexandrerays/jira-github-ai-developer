from fastapi import APIRouter

router = APIRouter()


@router.post("/github")
async def handle_github_webhook() -> dict[str, str]:
    return {"status": "not_implemented"}
