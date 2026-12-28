from fastapi import APIRouter

from ..schemas import Credentials, Token
from ..services import auth

router = APIRouter(tags=["auth"])


@router.post("/auth/token", response_model=Token)
async def issue_token(data: Credentials):
    return await auth.login(data)
