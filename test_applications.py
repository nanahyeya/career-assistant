from job_service import (
    save_job,
    get_jobs
)

from application_service import (
    add_application,
    get_application,
    get_applications,
    update_application
)

from sheets_service import now_kst


TEST_JOB = {
    "source": "TEST",
    "job_id": "TEST-001",
    "company": "[테스트] AI 개발 기업",
    "position": "AI Agent 개발자",
    "deadline": "2026-12-31"
}


# 1. 공고 저장
print("\n[채용공고 저장 테스트]")

result = save_job(
    **TEST_JOB,
    employment_type="정규직",
    location="서울",
    match_status="CONDITIONAL",
    match_reason="테스트용 추천 결과"
)

assert result["status"] in {
    "created", "already_exists"
}

print("공고 저장 성공")


# 2. 공고 중복 등록 방지
print("\n[공고 중복 등록 테스트]")

result = save_job(**TEST_JOB)

assert result["status"] == "already_exists"

print("공고 중복 등록 방지 성공")


# 3. 지원 예정 공고 등록
print("\n[지원 예정 공고 등록 테스트]")

result = add_application(**TEST_JOB)

assert result["status"] in {
    "created", "already_exists"
}

application_id = result[
    "application"
]["application_id"]

print("지원 예정 공고 등록 성공")


# 4. 지원 내역 중복 방지
print("\n[지원 내역 중복 등록 테스트]")

result = add_application(**TEST_JOB)

assert result["status"] == "already_exists"

print("지원 내역 중복 등록 방지 성공")


# 5. 지원 상태 변경
print("\n[지원 완료 상태 변경 테스트]")

result = update_application(
    application_id=application_id,
    status="APPLIED",
    applied_at=now_kst(),
    next_action="서류전형 결과 대기"
)

assert result["status"] == "updated"
assert result["application"]["status"] == "APPLIED"

print("지원 상태 변경 성공")


# 6. 서류 합격 상태 변경
print("\n[서류 합격 상태 변경 테스트]")

result = update_application(
    application_id=application_id,
    status="DOCUMENT_PASSED",
    next_action="후속 전형 일정 확인"
)

assert result["application"]["status"] == (
    "DOCUMENT_PASSED"
)

print("서류 합격 상태 변경 성공")


# 7. 상태별 조회
print("\n[상태별 조회 테스트]")

result = get_applications(
    status="DOCUMENT_PASSED"
)

assert any(
    row["application_id"] == application_id
    for row in result["applications"]
)

print("상태별 조회 성공")


# 8. 최종 데이터 확인
print("\n[최종 지원 내역]")

record = get_application(application_id)

for key, value in record.items():
    print(f"{key}: {value}")

print("\n모든 테스트 성공")
