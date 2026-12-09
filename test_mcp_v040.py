import os
import json

from urllib.request import Request, urlopen
from urllib.error import HTTPError


MCP_URL = "http://127.0.0.1:8000/mcp"
API_KEY = os.environ["CAREER_MCP_API_KEY"]


def call_tool(name, arguments, request_id):

    payload = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {
            "name": name,
            "arguments": arguments
        }
    }

    request = Request(
        MCP_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "x-career-api-key": API_KEY
        },
        method="POST"
    )

    with urlopen(request, timeout=120) as response:
        result = json.loads(response.read())

    assert "error" not in result, result

    result = result["result"]

    assert not result.get("isError"), result

    text = result["content"][0]["text"]
    data = json.loads(text)

    print("도구:", name)
    print("상태:", data.get("status"))
    print("실제 MCP 텍스트 크기:", len(text))

    assert len(text) < 5000, "MCP 응답 크기 초과"

    return data


print("[테스트 1. 고용24 경량 목록 조회]")

work24 = call_tool(
    "search_work24_job_batch",
    {
        "page": 1,
        "page_size": 10,
        "offset": 0,
        "exclude_public": True,
        "ongoing_only": True
    },
    1
)

assert work24["status"] == "success"
assert work24["retrieved_count"] == len(work24["jobs"])

print("조회 건수:", work24["retrieved_count"])
print("전체 페이지:", work24["total_pages"])
print("테스트 1 성공")


print("\n[테스트 2. JOB-ALIO 경량 목록 조회]")

jobalio = call_tool(
    "search_jobalio_job_batch",
    {
        "ncsCdLst": "R600020",
        "ongoingYn": "Y",
        "page": 1,
        "page_size": 10,
        "offset": 0
    },
    2
)

assert jobalio["status"] == "success"
assert jobalio["retrieved_count"] == len(jobalio["jobs"])

print("조회 건수:", jobalio["retrieved_count"])
print("전체 페이지:", jobalio["total_pages"])
print("테스트 2 성공")


print("\n[테스트 3. 고용24 상세 조회]")

work24_detail = call_tool(
    "get_work24_detail_chunk",
    {
        "job_id": "188000",
        "offset": 0
    },
    3
)

assert work24_detail["status"] == "success"
assert work24_detail["chunk_text"]

print("추가 분할 필요:", work24_detail["has_more"])
print("테스트 3 성공")


print("\n[테스트 4. JOB-ALIO 상세 조회]")

job_id = int(jobalio["jobs"][0]["job_id"])

jobalio_detail = call_tool(
    "get_jobalio_detail_chunk",
    {
        "job_id": job_id,
        "offset": 0
    },
    4
)

assert jobalio_detail["status"] == "success"
assert jobalio_detail["chunk_text"]

print("추가 분할 필요:", jobalio_detail["has_more"])
print("테스트 4 성공")


print("\n[테스트 5. 기존 사용자 프로필 조회]")

profile = call_tool(
    "get_my_profile",
    {},
    5
)

assert profile["status"] == "success"
assert profile["profile"]

print("테스트 5 성공")


print("\n[테스트 6. 인증 없는 접근 차단]")

request = Request(
    MCP_URL,
    data=json.dumps({
        "jsonrpc": "2.0",
        "id": 6,
        "method": "tools/call",
        "params": {
            "name": "get_my_profile",
            "arguments": {}
        }
    }).encode("utf-8"),
    headers={
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"
    },
    method="POST"
)

try:
    with urlopen(request, timeout=30):
        raise AssertionError("인증 없는 접근이 허용됐습니다.")

except HTTPError as error:
    assert error.code == 401
    print("HTTP Status:", error.code)

print("테스트 6 성공")

print("\n[v0.4.0 MCP 통합 테스트 전체 성공]")
