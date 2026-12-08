import json

from work24_service import get_work24_job_details


# 테스트 1. 정상적인 일괄 조회

print("[테스트 1. 정상 일괄 조회]")

result = get_work24_job_details([
    "188000",
    "187555",
    "188167"
])

summary = {
    key: value
    for key, value in result.items()
    if key != "jobs"
}

print(json.dumps(
    summary,
    ensure_ascii=False,
    indent=2
))

assert result["status"] == "success"
assert result["success_count"] == 3
assert result["failed_count"] == 0

for job in result["jobs"]:

    print(
        f"- {job['job_id']} | "
        f"{job['company']} | "
        f"{job['title']}"
    )

print("[테스트 1 성공]")


# 테스트 2. 중복 및 잘못된 ID 처리

print("\n[테스트 2. 입력값 검증]")

result = get_work24_job_details([
    "188000",
    "188000",
    "INVALID_ID"
])

summary = {
    key: value
    for key, value in result.items()
    if key != "jobs"
}

print(json.dumps(
    summary,
    ensure_ascii=False,
    indent=2
))

assert result["status"] == "partial"
assert result["requested_count"] == 3
assert result["unique_valid_count"] == 1
assert result["success_count"] == 1
assert result["invalid_count"] == 1

print("[테스트 2 성공]")


# 테스트 3. 빈 배열 처리

print("\n[테스트 3. 빈 배열 처리]")

result = get_work24_job_details([])

assert result["status"] == "empty"
assert result["success_count"] == 0
assert result["jobs"] == []

print("[테스트 3 성공]")


# 테스트 4. 최대 조회 건수 제한

print("\n[테스트 4. 최대 조회 건수 제한]")

try:

    get_work24_job_details([
        str(i) for i in range(1, 22)
    ])

except ValueError:

    print("[테스트 4 성공]")

else:

    raise AssertionError(
        "최대 조회 건수 제한 실패"
    )


print("\n[전체 일괄 조회 테스트 성공]")
