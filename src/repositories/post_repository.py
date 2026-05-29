from sqlalchemy.ext.asyncio import AsyncSession

from src.models.post import Post
from src.schemas.post import PostCreateRequest


class PostRepository:
    @staticmethod
    async def create_post(session: AsyncSession, request: PostCreateRequest) -> Post:
        """게시글을 DB 세션에 추가합니다. flush 후 반환하여 commit 경계는 서비스에서 관리합니다."""
        post = Post(title=request.title, content=request.content)
        session.add(post)
        await session.flush()
        return post
