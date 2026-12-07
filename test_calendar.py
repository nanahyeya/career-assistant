from calendar_service import (
    create_calendar_event,
    get_schedules
)

from application_service import get_applications


# 기존 테스트 지원 내역 조회
result = get_applications()

application = next(
    (
        row for row in result["applications"]
        if row["source"] == "TEST"
        and row["job_id"] == "TEST-001"
    ),
    None
)

assert application is not None

application_id = application["application_id"]


TEST_EVENT = {
    "application_id": application_id,
    "event_type": "INTERVIEW",
    "title": "[테스트] AI 개발 기업 면접",
    "start_datetime": "2026-12-14T14:00:00+09:00",
    "end_datetime": "2026-12-14T15:00:00+09:00",
    "location": "온라인 화상 면접",
    "source_message_id": "1a25136983aeb36d"
}


# 1. 일정 등록
print("\n[Calendar 일정 등록 테스트]")

result = create_calendar_event(**TEST_EVENT)

assert result["status"] in {
    "created", "already_exists"
}

print("등록 상태:", result["status"])
print("일정 등록 성공")

print(
    "Calendar 주소:",
    result["calendar_url"]
)


# 2. 중복 일정 등록 방지
print("\n[중복 일정 등록 테스트]")

result = create_calendar_event(**TEST_EVENT)

assert result["status"] == "already_exists"

print("중복 일정 등록 방지 성공")


# 3. 일정 조회
print("\n[일정 조회 테스트]")

result = get_schedules(
    application_id=application_id
)

matching = [
    row for row in result["schedules"]
    if row["event_type"] == "INTERVIEW"
    and row["start_datetime"] == TEST_EVENT["start_datetime"]
]

assert len(matching) == 1

print("일정 조회 성공")

for key, value in matching[0].items():
    print(f"{key}: {value}")


print("\n모든 Calendar 테스트 성공")
