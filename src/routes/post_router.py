from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.postgres import get_db_session
from src.schemas.post import PostCreateRequest, PostResponse
from src.services.post_service import PostService

router = APIRouter(prefix="/posts", tags=["posts"])


@router.post(
    "",
    status_code=201,
    response_model=PostResponse,
    summary="게시글 생성",
    description="새 게시글을 생성합니다. 제목은 1~200자, 본문은 1~10000자여야 합니다.",
    responses={
        201: {"description": "게시글 생성 성공"},
        422: {"description": "요청 본문 검증 실패 — 제목/본문 길이 또는 공백 위반"},
        500: {"description": "예상하지 못한 DB 또는 서버 오류"},
    },
)
async def create_post(
    request: PostCreateRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> PostResponse:
    post = await PostService.create_post(session, request)
    return PostResponse.model_validate(post)
