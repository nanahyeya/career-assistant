import os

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


mcp = FastMCP(
    "Career Assistant MCP",
    host="0.0.0.0",
    port=int(os.environ.get("PORT", "8000")),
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
        "version": "0.2.0"
    }


# 사용자 프로필

mcp.add_tool(
    get_user_profile,
    description=(
        "저장된 사용자 프로필을 조회합니다. "
        "희망 직무, 학력, 기술 스택, 프로젝트 경험을 "
        "확인할 때 사용합니다."
    )
)

mcp.add_tool(
    save_user_profile,
    description=(
        "사용자가 제공한 프로필을 저장하거나 수정합니다. "
        "확인되지 않은 정보를 임의로 추가하지 않습니다."
    )
)


# 채용공고 관리

mcp.add_tool(
    get_jobs,
    description="이전에 저장한 채용공고를 조회합니다."
)

mcp.add_tool(
    save_job,
    description=(
        "실제로 조회하고 평가한 채용공고를 저장합니다. "
        "동일한 출처, 공고 ID, 직무의 중복 저장을 방지합니다."
    )
)


# 지원 현황 관리

mcp.add_tool(
    get_applications,
    description=(
        "등록된 지원 내역과 현재 전형 상태를 조회합니다. "
        "특정 상태로 필터링할 수 있습니다."
    )
)

mcp.add_tool(
    add_application,
    description=(
        "사용자가 지원하기로 선택한 공고를 등록합니다. "
        "최초 등록 상태는 지원 예정(INTERESTED)입니다. "
        "실제 입사지원서를 제출하는 기능은 아닙니다."
    )
)

mcp.add_tool(
    update_application,
    description=(
        "기존 지원 내역의 전형 상태와 후속 행동을 수정합니다. "
        "반드시 사용자 요청 또는 확인된 전형 결과가 있어야 합니다."
    )
)


# Gmail 이메일 관리

mcp.add_tool(
    get_recruitment_emails,
    description=(
        "Gmail에서 최근 채용 관련 이메일을 조회합니다. "
        "발신자, 제목, 수신 시간, 본문을 반환하며 "
        "기본적으로 이미 처리한 이메일은 제외합니다."
    )
)

mcp.add_tool(
    save_email_log,
    description=(
        "채용 이메일의 분석 및 처리 결과를 기록합니다. "
        "관련 작업이 모두 성공한 후에만 "
        "PROCESSED 상태로 기록합니다."
    )
)


# Google Calendar 일정 관리

mcp.add_tool(
    get_schedules,
    description=(
        "기존 지원 내역과 연결된 전형 일정을 조회합니다."
    )
)

mcp.add_tool(
    create_calendar_event,
    description=(
        "확인된 채용 전형 일정을 Google Calendar에 등록합니다. "
        "등록된 application_id와 명확한 시작 및 종료 시간이 "
        "필요합니다. 동일 일정의 중복 등록을 방지합니다. "
        "시간이 불명확하면 임의로 생성하지 않습니다."
    )
)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
