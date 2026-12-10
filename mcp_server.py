import os
import json
import hmac
import uvicorn

from stability_support import safe_tool

from job_batch_service import (
    search_work24_job_batch,
    search_jobalio_job_batch,
    get_work24_detail_chunk,
    get_jobalio_detail_chunk
)

from jobalio_service import (
    search_jobalio_jobs,
    get_jobalio_job_detail,
    get_jobalio_job_details
)

from work24_service import (
    collect_work24_jobs,
    get_work24_job_detail,
    get_work24_job_details
)

from mcp.server.fastmcp import FastMCP

from profile_service import (
    get_user_profile,
    save_user_profile
)

from job_service import (
    get_jobs,
    save_job
)

from application_service import (
    get_applications,
    add_application,
    update_application
)

from gmail_service import (
    get_recruitment_emails,
    save_email_log
)

from calendar_service import (
    get_schedules,
    create_calendar_event
)

PORT = int(os.environ.get("PORT", "8000"))

mcp = FastMCP(
    "Career Assistant MCP",
    host="0.0.0.0",
    port=PORT,
    streamable_http_path="/mcp",
    stateless_http=True,
    json_response=True
)

@mcp.tool()
def health_check() -> dict:
    """MCP 서버의 연결 상태를 확인합니다."""

    return {
        "status": "success",
        "service": "Career Assistant MCP",
        "version": "0.5.0"
    }

# MCP 전용 인터페이스

def get_my_profile() -> dict:
    """현재 사용자의 저장된 프로필을 조회합니다."""

    return get_user_profile(
        user_id="default_user"
    )


def save_my_profile(profile: dict) -> dict:
    """현재 사용자의 전체 프로필을 저장합니다."""

    return save_user_profile(
        profile=profile,
        user_id="default_user"
    )


def list_my_applications(
    application_status: str = ""
) -> dict:
    """지원 내역을 조회합니다.
    상태가 비어 있으면 전체 내역을 반환합니다.
    """

    return get_applications(
        status=application_status.strip() or None
    )


def update_my_application(
    application_id: str,
    application_status: str = "",
    next_action: str = None,
    notes: str = None,
    applied_at: str = None
) -> dict:
    """기존 지원 내역의 상태 및 후속 행동을 수정합니다."""

    return update_application(
        application_id=application_id,
        status=application_status.strip() or None,
        next_action=next_action,
        notes=notes,
        applied_at=applied_at
    )

# 사용자 프로필

mcp.add_tool(
    safe_tool(get_my_profile),
    description=(
        "현재 사용자의 저장된 프로필을 조회합니다. "
        "희망 직무, 학력, 기술 스택, 프로젝트 경험을 "
        "확인할 때 사용합니다. "
        "사용자 ID는 서버에서 관리합니다."
    )
)

mcp.add_tool(
    safe_tool(save_my_profile),
    description=(
        "현재 사용자의 전체 프로필을 저장합니다. "
        "일부 항목을 수정할 때는 기존 프로필을 "
        "먼저 조회한 후 변경 사항을 반영합니다. "
        "확인되지 않은 정보를 임의로 추가하지 않습니다."
    )
)


# 채용공고 관리

mcp.add_tool(
    safe_tool(get_jobs),
    description="이전에 저장한 채용공고를 조회합니다."
)

mcp.add_tool(
    safe_tool(save_job),
    description=(
        "실제로 조회하고 평가한 채용공고를 저장합니다. "
        "동일한 출처, 공고 ID, 직무의 중복 저장을 방지합니다."
    )
)


# 지원 현황 관리

mcp.add_tool(
    safe_tool(list_my_applications),
    description=(
        "등록된 지원 내역과 현재 전형 상태를 조회합니다. "
        "application_status가 비어 있으면 전체 내역을 "
        "반환하며 특정 상태로 필터링할 수 있습니다."
    )
)

mcp.add_tool(
    safe_tool(add_application),
    description=(
        "사용자가 지원하기로 선택한 공고를 등록합니다. "
        "최초 등록 상태는 지원 예정(INTERESTED)입니다. "
        "실제 입사지원서를 제출하는 기능은 아닙니다."
    )
)

mcp.add_tool(
    safe_tool(update_my_application),
    description=(
        "기존 지원 내역의 전형 상태와 후속 행동을 수정합니다. "
        "application_status가 비어 있으면 기존 상태를 "
        "유지합니다. 반드시 사용자 요청 또는 "
        "확인된 전형 결과가 있어야 합니다."
    )
)


# Gmail 이메일 관리

mcp.add_tool(
    safe_tool(get_recruitment_emails),
    description=(
        "Gmail에서 최근 채용 관련 이메일을 조회합니다. "
        "발신자, 제목, 수신 시간, 본문을 반환하며 "
        "기본적으로 이미 처리한 이메일은 제외합니다."
    )
)

mcp.add_tool(
    safe_tool(save_email_log),
    description=(
        "채용 이메일의 분석 및 처리 결과를 기록합니다. "
        "관련 작업이 모두 성공한 후에만 "
        "PROCESSED 상태로 기록합니다."
    )
)


# Google Calendar 일정 관리

mcp.add_tool(
    safe_tool(get_schedules),
    description=(
        "기존 지원 내역과 연결된 전형 일정을 조회합니다."
    )
)

mcp.add_tool(
    safe_tool(create_calendar_event),
    description=(
        "확인된 채용 전형 일정을 Google Calendar에 등록합니다. "
        "등록된 application_id와 명확한 시작 및 종료 시간이 "
        "필요합니다. 동일 일정의 중복 등록을 방지합니다. "
        "시간이 불명확하면 임의로 생성하지 않습니다."
    )
)

mcp.add_tool(
    safe_tool(collect_work24_jobs),
    description=(
        "고용24 공채속보에서 현재 지원 가능한 "
        "채용공고를 수집합니다. "
        "페이지 반복 조회와 중복 제거 및 "
        "기업 유형과 접수 기간 필터링을 수행합니다."
    )
)

mcp.add_tool(
    safe_tool(get_work24_job_detail),
    description=(
        "고용24 공채속보 공고 ID를 이용해 "
        "모집 직무, 담당 업무, 지원 자격, "
        "근무지, 전형 절차 및 자기소개서 문항 등 "
        "상세 정보를 조회합니다."
    )
)

mcp.add_tool(
    safe_tool(get_work24_job_details),
    description=(
        "선별된 고용24 공고 ID 배열을 받아 "
        "최대 20건의 상세 정보를 일괄 조회합니다. "
        "중복 ID 제거 및 입력값 검증을 수행하며 "
        "일부 조회가 실패해도 성공한 결과를 반환합니다."
    )
)

# JOB-ALIO 공공기관 채용공고 검색

mcp.add_tool(
    safe_tool(search_jobalio_jobs),
    description=(
        "JOB-ALIO 공공기관 채용공고를 검색합니다. "
        "직종, 고용형태, 경력, 학력, 근무지역, "
        "공고 제목 및 진행 여부를 조건으로 조회합니다."
    )
)

mcp.add_tool(
    safe_tool(get_jobalio_job_detail),
    description=(
        "공공기관 채용공고 ID를 이용해 "
        "지원 자격, 우대사항, 결격 사유, "
        "전형 절차 및 첨부파일 정보를 조회합니다."
    )
)

mcp.add_tool(
    safe_tool(get_jobalio_job_details),
    description=(
        "선별된 공공기관 채용공고 ID 배열을 받아 "
        "최대 20건의 상세 정보를 일괄 조회합니다. "
        "중복 제거 및 부분 실패 처리를 수행합니다."
    )
)

# 채용공고 경량 및 분할 조회

mcp.add_tool(
    safe_tool(search_work24_job_batch),
    description=(
        "고용24 채용공고의 핵심 정보를 페이지별로 조회합니다. "
        "1차 공고 평가에 사용합니다. "
        "has_more가 true이면 next_page와 next_offset을 "
        "사용해 동일한 검색 조건으로 추가 조회합니다."
    )
)

mcp.add_tool(
    safe_tool(search_jobalio_job_batch),
    description=(
        "JOB-ALIO 공공기관 채용공고의 핵심 정보를 "
        "검색 조건에 따라 페이지별로 조회합니다. "
        "has_more가 true이면 다음 조회 위치를 사용합니다."
    )
)

mcp.add_tool(
    safe_tool(get_work24_detail_chunk),
    description=(
        "고용24 상세 공고의 원문을 분할 조회합니다. "
        "최초 offset은 0입니다. "
        "이후 호출에는 next_offset과 이전 revision을 "
        "expected_revision으로 전달합니다. "
        "전체 원문을 확보한 뒤 상세 평가합니다."
    )
)

mcp.add_tool(
    safe_tool(get_jobalio_detail_chunk),
    description=(
        "JOB-ALIO 상세 공고의 원문을 분할 조회합니다. "
        "최초 offset은 0입니다. "
        "이후 호출에는 next_offset과 이전 revision을 "
        "expected_revision으로 전달합니다. "
        "전체 원문을 확보한 뒤 상세 평가합니다."
    )
)


mcp_app = mcp.streamable_http_app()


async def send_error(send, status, message):

    body = json.dumps({
        "error": message
    }).encode("utf-8")

    await send({
        "type": "http.response.start",
        "status": status,
        "headers": [
            (b"content-type", b"application/json")
        ]
    })

    await send({
        "type": "http.response.body",
        "body": body
    })


async def app(scope, receive, send):

    if scope["type"] != "http":
        await mcp_app(scope, receive, send)
        return

    # v0.1.1에서 검수를 통과한 경로 호환 설정
    if scope["path"] in ("/", "/mcp/"):

        scope = dict(scope)
        scope["path"] = "/mcp"
        scope["raw_path"] = b"/mcp"

    headers = dict(scope.get("headers", []))

    expected_key = os.getenv(
        "CAREER_MCP_API_KEY", ""
    ).encode("utf-8")

    provided_key = headers.get(
        b"x-career-api-key", b""
    )

    authenticated = bool(
        expected_key
        and provided_key
        and hmac.compare_digest(
            expected_key,
            provided_key
        )
    )

    # 인증된 요청은 MCP 서버에 전달
    if authenticated:
        await mcp_app(scope, receive, send)
        return

    # 인증되지 않은 요청은 허용된 MCP 메서드만 접근
    if scope["method"] != "POST":

        await send_error(
            send, 401, "Unauthorized"
        )
        return

    body = b""

    while True:

        message = await receive()

        if message["type"] == "http.disconnect":
            return

        body += message.get("body", b"")

        if len(body) > 1024 * 1024:

            await send_error(
                send, 413, "Request too large"
            )
            return

        if not message.get("more_body", False):
            break

    try:
        request = json.loads(body)

    except (ValueError, UnicodeDecodeError):

        await send_error(
            send, 400, "Invalid JSON"
        )
        return

    # 인증되지 않은 JSON-RPC 일괄 요청 차단
    if not isinstance(request, dict):

        await send_error(
            send, 401, "Unauthorized"
        )
        return

    method = request.get("method")
    params = request.get("params") or {}

    allowed = method in (
        "initialize",
        "tools/list",
        "ping",
        "notifications/initialized"
    )

    if (
        method == "tools/call"
        and isinstance(params, dict)
        and params.get("name") == "health_check"
    ):
        allowed = True

    if not allowed:

        await send_error(
            send, 401, "Unauthorized"
        )
        return

    # 읽어 둔 요청 본문을 MCP 서버에 다시 전달
    replayed = False

    async def replay_receive():

        nonlocal replayed

        if not replayed:

            replayed = True

            return {
                "type": "http.request",
                "body": body,
                "more_body": False
            }

        return await receive()

    await mcp_app(
        scope,
        replay_receive,
        send
    )


if __name__ == "__main__":

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=PORT
    )

