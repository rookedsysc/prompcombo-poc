"""FastAPI 블랙박스 테스트 — 앱 기동 후 실제 HTTP 요청으로 API 동작 검증"""

import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Any

import httpx

BASE_URL = "http://127.0.0.1:8000"
STARTUP_TIMEOUT_SECONDS = 15


@dataclass
class TestCase:
    name: str
    method: str
    path: str
    expected_status: int
    body: dict[str, Any] | None = None


@dataclass
class TestResult:
    name: str
    passed: bool
    actual_status: int
    expected_status: int
    detail: str = ""


TEST_CASES: list[TestCase] = [
    TestCase(
        name="헬스 체크",
        method="GET",
        path="/health",
        expected_status=200,
    ),
    TestCase(
        name="게시글 생성 - 정상",
        method="POST",
        path="/posts",
        expected_status=201,
        body={"title": "테스트 제목", "content": "테스트 본문입니다."},
    ),
    TestCase(
        name="게시글 생성 - 제목 공백만",
        method="POST",
        path="/posts",
        expected_status=422,
        body={"title": "   ", "content": "본문"},
    ),
    TestCase(
        name="게시글 생성 - 제목 200자 초과",
        method="POST",
        path="/posts",
        expected_status=422,
        body={"title": "가" * 201, "content": "본문"},
    ),
    TestCase(
        name="게시글 생성 - 본문 공백만",
        method="POST",
        path="/posts",
        expected_status=422,
        body={"title": "제목", "content": "   "},
    ),
    TestCase(
        name="게시글 생성 - 본문 10000자 초과",
        method="POST",
        path="/posts",
        expected_status=422,
        body={"title": "제목", "content": "a" * 10001},
    ),
    TestCase(
        name="게시글 생성 - title 필드 누락",
        method="POST",
        path="/posts",
        expected_status=422,
        body={"content": "본문"},
    ),
    TestCase(
        name="게시글 생성 - content 필드 누락",
        method="POST",
        path="/posts",
        expected_status=422,
        body={"title": "제목"},
    ),
    TestCase(
        name="게시글 생성 - 빈 바디",
        method="POST",
        path="/posts",
        expected_status=422,
        body={},
    ),
]


def wait_for_server(client: httpx.Client) -> bool:
    deadline = time.time() + STARTUP_TIMEOUT_SECONDS
    while time.time() < deadline:
        try:
            response = client.get(f"{BASE_URL}/health", timeout=1.0)
            if response.status_code == 200:
                return True
        except (httpx.ConnectError, httpx.TimeoutException):
            time.sleep(0.3)
    return False


def run_test(client: httpx.Client, tc: TestCase) -> TestResult:
    try:
        if tc.method == "GET":
            response = client.get(f"{BASE_URL}{tc.path}")
        else:
            response = client.post(f"{BASE_URL}{tc.path}", json=tc.body)

        passed = response.status_code == tc.expected_status
        return TestResult(
            name=tc.name,
            passed=passed,
            actual_status=response.status_code,
            expected_status=tc.expected_status,
        )
    except Exception as exc:
        return TestResult(
            name=tc.name,
            passed=False,
            actual_status=-1,
            expected_status=tc.expected_status,
            detail=str(exc),
        )


def print_summary(results: list[TestResult]) -> bool:
    passed_count = sum(1 for r in results if r.passed)
    total = len(results)

    print("\n" + "=" * 55)
    print(f"  결과: {passed_count}/{total} 통과")
    print("=" * 55)

    for result in results:
        icon = "PASS" if result.passed else "FAIL"
        print(f"  [{icon}] {result.name}")
        if not result.passed:
            print(f"         기대 상태: {result.expected_status}  /  실제 상태: {result.actual_status}")
            if result.detail:
                print(f"         오류: {result.detail}")

    print("=" * 55 + "\n")
    return passed_count == total


def main() -> None:
    print("FastAPI 앱 기동 중...")
    proc = subprocess.Popen(
        ["uv", "run", "uvicorn", "src.main:app", "--host", "127.0.0.1", "--port", "8000"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        with httpx.Client(timeout=5.0) as client:
            if not wait_for_server(client):
                print(f"서버가 {STARTUP_TIMEOUT_SECONDS}초 안에 응답하지 않습니다.")
                proc.terminate()
                sys.exit(1)

            print("서버 준비 완료 — 블랙박스 테스트 시작\n")
            results = [run_test(client, tc) for tc in TEST_CASES]

        all_passed = print_summary(results)
        sys.exit(0 if all_passed else 1)
    finally:
        proc.terminate()
        proc.wait()


if __name__ == "__main__":
    main()
