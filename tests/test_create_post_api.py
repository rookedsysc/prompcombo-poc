import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_post_success(async_client: AsyncClient) -> None:
    # Given
    payload = {
        "title": "FastAPI PostgreSQL 운영 가이드",
        "content": "비동기 DB 연결과 세션 관리 원칙을 정리합니다.",
    }

    # When
    response = await async_client.post("/posts", json=payload)

    # Then
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == payload["title"]
    assert body["content"] == payload["content"]
    assert "id" in body
    assert "created_at" in body
    assert "updated_at" in body


@pytest.mark.asyncio
async def test_create_post_empty_title_returns_422(async_client: AsyncClient) -> None:
    # Given
    payload = {"title": "", "content": "본문 내용"}

    # When
    response = await async_client.post("/posts", json=payload)

    # Then
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_post_whitespace_title_returns_422(async_client: AsyncClient) -> None:
    # Given
    payload = {"title": "   ", "content": "본문 내용"}

    # When
    response = await async_client.post("/posts", json=payload)

    # Then
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_post_empty_content_returns_422(async_client: AsyncClient) -> None:
    # Given
    payload = {"title": "제목", "content": ""}

    # When
    response = await async_client.post("/posts", json=payload)

    # Then
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_post_title_too_long_returns_422(async_client: AsyncClient) -> None:
    # Given
    payload = {"title": "a" * 201, "content": "본문 내용"}

    # When
    response = await async_client.post("/posts", json=payload)

    # Then
    assert response.status_code == 422
