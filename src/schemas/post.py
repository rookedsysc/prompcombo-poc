from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PostCreateRequest(BaseModel):
    """게시글 생성 요청 DTO"""

    title: str = Field(..., description="게시글 제목 (1자 이상 200자 이하)")
    content: str = Field(..., description="게시글 본문 (1자 이상 10000자 이하)")

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("제목은 공백만으로 구성될 수 없습니다.")
        if len(stripped) > 200:
            raise ValueError("제목은 200자를 초과할 수 없습니다.")
        return stripped

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("본문은 공백만으로 구성될 수 없습니다.")
        if len(stripped) > 10000:
            raise ValueError("본문은 10000자를 초과할 수 없습니다.")
        return stripped


class PostResponse(BaseModel):
    """게시글 응답 DTO"""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., description="게시글 ID")
    title: str = Field(..., description="게시글 제목")
    content: str = Field(..., description="게시글 본문")
    created_at: datetime = Field(..., description="생성 시각 (UTC)")
    updated_at: datetime = Field(..., description="수정 시각 (UTC)")
