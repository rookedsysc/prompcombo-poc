# FastAPI 게시글 생성 POST API 구현 계획

## Business Goal
FastAPI 기반 서비스에서 게시글을 안정적으로 생성할 수 있는 POST API를 제공한다. PostgreSQL 비동기 연결, 요청 단위 세션, 명확한 DTO 검증, Alembic 마이그레이션, 테스트 가능한 계층 구조를 갖춰 이후 조회/수정/삭제 API로 확장하기 쉬운 최소 기반을 만든다.

Assumption: 현재 저장소에는 애플리케이션 코드가 없고 `fastapi-postgresql-best-practices.mdx` 조사 문서만 존재하므로, 신규 FastAPI 프로젝트를 구성하는 greenfield 계획으로 작성한다.

## Scope
- **In Scope**: FastAPI 앱 골격, PostgreSQL async SQLAlchemy 설정, `posts` 테이블 모델, 게시글 생성 요청/응답 DTO, `POST /posts` 라우터, 서비스/리포지토리 계층, Alembic 마이그레이션, 단위/통합 테스트, 실행/검증 명령 정리
- **Out of Scope**: 인증/인가, 파일 업로드, 태그/카테고리, 게시글 조회/수정/삭제, 페이지네이션, 검색, 캐시, 배포 파이프라인

## Codebase Analysis Summary
현재 저장소는 문서 중심 구조이며 FastAPI 애플리케이션 파일, Python 의존성 파일, 테스트 코드가 없다. 기존 문서 `fastapi-postgresql-best-practices.mdx`에는 `postgresql+asyncpg://` 스킴, SQLAlchemy 2.0 async 엔진, `async_sessionmaker(expire_on_commit=False)`, 요청 단위 세션 주입, `lifespan` 기반 엔진 정리, Alembic 사용 원칙이 정리되어 있다. 이 계획은 해당 원칙을 구현 기준으로 삼는다.

### Relevant Files
| File | Role | Action |
|------|------|--------|
| `pyproject.toml` | Python 의존성, ruff, mypy, pytest 설정 | Create |
| `.env.example` | 필요한 환경 변수 예시 | Create |
| `src/main.py` | FastAPI 앱 생성, 라우터 등록, lifespan 설정 | Create |
| `src/core/config.py` | Pydantic Settings 기반 환경 설정 | Create |
| `src/database/postgres.py` | async engine, sessionmaker, `get_db_session` 정의 | Create |
| `src/database/base.py` | SQLAlchemy Declarative Base 정의 | Create |
| `src/models/post.py` | `Post` ORM 모델 | Create |
| `src/schemas/post.py` | `PostCreateRequest`, `PostResponse` DTO | Create |
| `src/repositories/post_repository.py` | 게시글 저장 DB 접근 로직 | Create |
| `src/services/post_service.py` | 게시글 생성 유스케이스 | Create |
| `src/routes/post_router.py` | `POST /posts` APIRouter | Create |
| `alembic/env.py` | async migration 환경 및 모델 metadata 연결 | Create |
| `alembic/versions/{revision}_create_posts_table.py` | `posts` 테이블 생성 마이그레이션 | Create |
| `tests/conftest.py` | 테스트 DB 세션 및 app fixture | Create |
| `tests/test_create_post_api.py` | 게시글 생성 API 테스트 | Create |
| `fastapi-postgresql-best-practices.mdx` | DB 연결 운영 원칙 참고 문서 | Reference |

### Conventions to Follow
| Convention | Source | Rule |
|-----------|--------|------|
| Python tooling | `/Users/rookedsysc/.claude/framework/PYTHON.md` | `uv`, `uvicorn`, `ruff`, `mypy`를 사용하고 타입을 명시한다. |
| Package files | `/Users/rookedsysc/.claude/framework/PYTHON.md` | `__init__.py` 파일은 작성하지 않는다. |
| DTO naming | `/Users/rookedsysc/.claude/core/BACKEND.md` | Request DTO는 `*Request`, Response DTO는 `*Response`로 끝낸다. |
| API description | `/Users/rookedsysc/.claude/core/BACKEND.md` | API 설명과 예외 케이스는 한국어로 명시한다. |
| Database datetime | `/Users/rookedsysc/.claude/core/BACKEND.md` | 날짜/시간은 UTC 기준으로 저장한다. |
| Async PostgreSQL | `fastapi-postgresql-best-practices.mdx` | `postgresql+asyncpg://`, `create_async_engine`, 요청 단위 `AsyncSession`을 사용한다. |
| Session lifecycle | `fastapi-postgresql-best-practices.mdx` | `expire_on_commit=False`, 예외 시 rollback, 앱 종료 시 `engine.dispose()`를 적용한다. |

## Architecture Decisions
| Decision | Choice | Rationale | Alternatives |
|----------|--------|-----------|--------------|
| DB access | SQLAlchemy 2.0 async + `asyncpg` | ORM 모델과 Alembic 마이그레이션을 일관되게 관리하고 FastAPI 비동기 처리와 맞춘다. | raw `asyncpg`, SQLModel |
| Layering | Router -> Service -> Repository | API 계약, 비즈니스 규칙, DB 접근 책임을 분리해 테스트 범위를 명확히 한다. | Router에서 직접 DB 처리 |
| Session scope | 요청 단위 `Depends(get_db_session)` | 세션 공유 경쟁 조건을 피하고 실패 시 rollback을 중앙화한다. | 전역 세션, 서비스 내부 세션 생성 |
| Commit boundary | Service에서 commit 처리 | 게시글 생성 유스케이스의 트랜잭션 경계를 한 곳에서 관리한다. | Repository에서 commit |
| Migration | Alembic 사용 | 운영 환경에서 `create_all` 호출을 피하고 스키마 변경 이력을 남긴다. | 앱 시작 시 `metadata.create_all` |
| Response status | `201 Created` | 리소스 생성 API의 REST 관례를 따른다. | `200 OK` |
| ID type | Integer primary key | 최소 구현에 적합하고 마이그레이션/테스트가 단순하다. | UUID primary key |

## API Contracts

### POST `/posts`
- Headers: `Content-Type: application/json`
- Request: `PostCreateRequest`
- Response: `PostResponse`
- Status Codes:
  - `201 Created`: 게시글 생성 성공
  - `422 Unprocessable Entity`: 요청 본문 검증 실패
  - `500 Internal Server Error`: 예상하지 못한 DB 또는 서버 오류
- Note: 인증은 이번 범위에서 제외한다.

#### `PostCreateRequest`
```json
{
  "title": "FastAPI PostgreSQL 운영 가이드",
  "content": "비동기 DB 연결과 세션 관리 원칙을 정리합니다."
}
```

Validation:
- `title`: 필수, 문자열, trim 후 1자 이상 200자 이하
- `content`: 필수, 문자열, trim 후 1자 이상 10000자 이하

#### `PostResponse`
```json
{
  "id": 1,
  "title": "FastAPI PostgreSQL 운영 가이드",
  "content": "비동기 DB 연결과 세션 관리 원칙을 정리합니다.",
  "created_at": "2026-05-29T00:00:00Z",
  "updated_at": "2026-05-29T00:00:00Z"
}
```

## Data Models

### Post
| Field | Type | Constraints |
|-------|------|-------------|
| `id` | `int` | PK, autoincrement |
| `title` | `str` | required, max length 200 |
| `content` | `str` | required, text |
| `created_at` | `datetime` | required, UTC, server default |
| `updated_at` | `datetime` | required, UTC, server default, update on change |

## Implementation Todos

### Todo 1: 프로젝트 의존성 및 기본 설정 구성
- **Priority**: 1
- **Dependencies**: none
- **Goal**: FastAPI 앱을 실행하고 정적 검증을 수행할 수 있는 Python 프로젝트 기반을 만든다.
- **Work**:
  - `pyproject.toml`을 생성하고 `fastapi`, `uvicorn`, `sqlalchemy`, `asyncpg`, `alembic`, `pydantic-settings`, `pytest`, `pytest-asyncio`, `httpx`, `ruff`, `mypy` 의존성을 정의한다.
  - ruff formatter/linter 설정과 mypy strict-ish 설정을 추가한다.
  - `.env.example`에 `DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/promcombo` 예시를 작성한다.
- **Convention Notes**: `uv` 기반 실행을 전제로 하며 모든 Python 함수에는 타입 힌트를 작성한다.
- **Verification**: `uv sync`, `uv run ruff check .`, `uv run mypy src` 실행 가능 여부를 확인한다.
- **Exit Criteria**: 의존성 설치와 기본 정적 검증 명령이 실패 없이 실행된다.
- **Status**: completed

### Todo 2: FastAPI 앱과 설정 로딩 골격 작성
- **Priority**: 1
- **Dependencies**: none
- **Goal**: 환경 설정을 주입받는 FastAPI 애플리케이션 엔트리포인트를 만든다.
- **Work**:
  - `src/core/config.py`에 `Settings` 클래스를 작성하고 `database_url`, `db_pool_size`, `db_max_overflow`, `db_pool_recycle`을 정의한다.
  - `src/main.py`에 `create_app()` 팩토리와 `app = create_app()`을 작성한다.
  - health check 용도인 `GET /health`를 추가해 앱 부팅을 검증한다.
- **Convention Notes**: 전역 설정 값은 `Settings` 객체로 모으되, 불필요한 확장 옵션은 추가하지 않는다.
- **Verification**: `uv run uvicorn src.main:app --reload` 실행 후 `GET /health`가 `200 OK`를 반환한다.
- **Exit Criteria**: 앱이 import 및 기동되고 health check가 통과한다.
- **Status**: completed

### Todo 3: 비동기 PostgreSQL 엔진과 세션 의존성 구현
- **Priority**: 2
- **Dependencies**: Todo 1, Todo 2
- **Goal**: 요청 단위 `AsyncSession` 주입과 앱 종료 시 커넥션 풀 정리를 구현한다.
- **Work**:
  - `src/database/base.py`에 SQLAlchemy Declarative Base를 정의한다.
  - `src/database/postgres.py`에 `create_async_engine`, `async_sessionmaker`, `get_db_session`을 구현한다.
  - `create_async_engine`에는 `pool_size`, `max_overflow`, `pool_recycle`, `pool_pre_ping=True`를 명시한다.
  - `get_db_session`은 `AsyncGenerator[AsyncSession, None]` 타입을 사용하고 예외 발생 시 rollback 후 re-raise한다.
  - `src/main.py`의 lifespan에서 종료 시 `engine.dispose()`를 호출한다.
- **Convention Notes**: `DATABASE_URL`은 반드시 `postgresql+asyncpg://` 스킴을 사용하도록 설정 검증을 추가한다.
- **Verification**: DB 연결 가능한 환경에서 앱 시작/종료 시 커넥션 풀 생성과 dispose가 오류 없이 동작하는지 확인한다.
- **Exit Criteria**: 라우터/서비스에서 `Depends(get_db_session)`로 세션을 주입받을 수 있다.
- **Status**: completed

### Todo 4: Post ORM 모델과 Alembic 마이그레이션 작성
- **Priority**: 3
- **Dependencies**: Todo 3
- **Goal**: 게시글 저장을 위한 `posts` 테이블 스키마를 코드와 마이그레이션으로 관리한다.
- **Work**:
  - `src/models/post.py`에 `Post` 모델을 작성한다.
  - `title`, `content`, `created_at`, `updated_at` 컬럼과 제약조건을 정의한다.
  - `alembic/env.py`를 async SQLAlchemy 설정에 맞게 구성하고 `Base.metadata`를 연결한다.
  - `alembic/versions/{revision}_create_posts_table.py`에 `posts` 테이블 생성/삭제 migration을 작성한다.
- **Convention Notes**: 운영 코드에서 `create_all`을 호출하지 않고 Alembic으로만 스키마를 생성한다. 날짜/시간은 UTC 기준으로 저장한다.
- **Verification**: `uv run alembic upgrade head` 후 DB에 `posts` 테이블이 생성되는지 확인한다.
- **Exit Criteria**: migration up/down이 모두 성공하고 모델 metadata가 Alembic에 연결된다.
- **Status**: completed

### Todo 5: 게시글 생성 DTO 작성
- **Priority**: 3
- **Dependencies**: Todo 1
- **Goal**: 요청 검증과 응답 직렬화 계약을 명확히 한다.
- **Work**:
  - `src/schemas/post.py`에 `PostCreateRequest`와 `PostResponse`를 작성한다.
  - `title`, `content` 필드에 길이 제한과 trim 검증을 적용한다.
  - `PostResponse`는 ORM 객체를 직렬화할 수 있도록 Pydantic v2 기준 `model_config = ConfigDict(from_attributes=True)`를 설정한다.
- **Convention Notes**: DTO 이름은 `Request`, `Response` 접미사를 사용하고 모든 필드 타입과 설명을 명시한다.
- **Verification**: DTO 단위 테스트로 빈 제목, 공백 제목, 길이 초과 제목, 정상 요청을 검증한다.
- **Exit Criteria**: 잘못된 입력은 422로 변환 가능한 validation error를 발생시키고 정상 입력은 DTO 생성에 성공한다.
- **Status**: completed

### Todo 6: Repository와 Service 계층 구현
- **Priority**: 4
- **Dependencies**: Todo 4, Todo 5
- **Goal**: 게시글 생성 유스케이스의 DB 저장 로직과 트랜잭션 경계를 분리한다.
- **Work**:
  - `src/repositories/post_repository.py`에 `PostRepository.create_post(session, request)`를 작성한다.
  - `src/services/post_service.py`에 `PostService.create_post(session, request)`를 작성한다.
  - Service에서 repository 호출 후 `session.commit()`과 `session.refresh(post)`를 수행한다.
  - commit 실패 시 세션 의존성의 rollback 흐름이 동작하도록 예외를 삼키지 않는다.
- **Convention Notes**: Repository는 flush/add 중심의 DB 접근만 담당하고, commit 경계는 Service에 둔다.
- **Verification**: 테스트 DB 세션으로 service 호출 시 `Post`가 저장되고 반환 객체에 `id`, `created_at`이 채워지는지 확인한다.
- **Exit Criteria**: service 단위 테스트가 통과하고 중복 책임 없이 계층이 분리된다.
- **Status**: completed

### Todo 7: `POST /posts` 라우터 구현
- **Priority**: 5
- **Dependencies**: Todo 3, Todo 5, Todo 6
- **Goal**: 클라이언트가 게시글을 생성할 수 있는 REST API를 제공한다.
- **Work**:
  - `src/routes/post_router.py`에 `router = APIRouter(prefix="/posts", tags=["posts"])`를 작성한다.
  - `@router.post("", status_code=201, response_model=PostResponse)` 엔드포인트를 구현한다.
  - `PostCreateRequest`와 `AsyncSession = Depends(get_db_session)`을 받아 `PostService.create_post`를 호출한다.
  - `src/main.py`에서 post router를 등록한다.
- **Convention Notes**: API 설명과 응답 설명은 한국어로 작성하고, 요청/응답 DTO를 엔드포인트 시그니처에 명확히 드러낸다.
- **Verification**: `httpx.AsyncClient` 기반 API 테스트로 정상 생성, 빈 제목, 빈 본문 케이스를 검증한다.
- **Exit Criteria**: 정상 요청은 `201 Created`와 `PostResponse`를 반환하고 잘못된 요청은 `422`를 반환한다.
- **Status**: completed

### Todo 8: 테스트 환경 및 자동 검증 구성
- **Priority**: 6
- **Dependencies**: Todo 2, Todo 3, Todo 4, Todo 7
- **Goal**: 구현 결과를 반복 가능하게 검증할 수 있는 테스트 기반을 만든다.
- **Work**:
  - `tests/conftest.py`에 테스트 DB URL, async engine, session fixture, app fixture를 구성한다.
  - `tests/test_create_post_api.py`에 API 통합 테스트를 작성한다.
  - 테스트 실행 전 migration 적용 또는 테스트 스키마 생성 전략을 하나로 확정해 문서화한다.
  - `README.md`에 개발 서버 실행, migration, test, lint, typecheck 명령을 추가한다.
- **Convention Notes**: 테스트는 Given-When-Then 구조를 따르고 외부 운영 DB에 연결하지 않도록 테스트 전용 `DATABASE_URL`을 사용한다.
- **Verification**: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy src`를 실행한다.
- **Exit Criteria**: 모든 자동 검증 명령이 통과하고 README만 보고 로컬 실행이 가능하다.
- **Status**: completed

## Verification Strategy
전체 구현 완료 후 다음 순서로 검증한다.
- `uv sync`
- `uv run ruff format --check .`
- `uv run ruff check .`
- `uv run mypy src`
- `uv run alembic upgrade head`
- `uv run pytest`
- `uv run uvicorn src.main:app --reload`
- `POST /posts` 수동 확인:

```bash
curl -X POST http://127.0.0.1:8000/posts \
  -H 'Content-Type: application/json' \
  -d '{"title":"FastAPI PostgreSQL 운영 가이드","content":"비동기 DB 연결과 세션 관리 원칙을 정리합니다."}'
```

## Progress Tracking
- Total Todos: 8
- Completed: 8
- Status: Execution complete

## Change Log
- 2026-05-29: Plan created
- 2026-05-29: Todo 1 completed — pyproject.toml, .env.example 생성 및 uv sync 성공
- 2026-05-29: Todo 2 completed — src/core/config.py, src/main.py 작성, health check 통과
- 2026-05-29: Todo 3 completed — src/database/base.py, src/database/postgres.py, lifespan dispose 구현
- 2026-05-29: Todo 4 completed — src/models/post.py, alembic/env.py, migration 생성 및 upgrade head 성공
- 2026-05-29: Todo 5 completed — src/schemas/post.py (PostCreateRequest, PostResponse) 작성 및 검증 통과
- 2026-05-29: Todo 6 completed — src/repositories/post_repository.py, src/services/post_service.py 구현
- 2026-05-29: Todo 7 completed — src/routes/post_router.py 구현, main.py에 라우터 등록
- 2026-05-29: Todo 8 completed — tests/conftest.py, tests/test_create_post_api.py 구현, 5/5 테스트 통과, mypy/ruff 통과
