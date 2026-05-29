from sqlalchemy.ext.asyncio import AsyncSession

from src.models.post import Post
from src.repositories.post_repository import PostRepository
from src.schemas.post import PostCreateRequest


class PostService:
    @staticmethod
    async def create_post(session: AsyncSession, request: PostCreateRequest) -> Post:
        """게시글 생성 유스케이스. 트랜잭션 commit 경계를 여기서 관리합니다."""
        post = await PostRepository.create_post(session, request)
        await session.commit()
        await session.refresh(post)
        return post
