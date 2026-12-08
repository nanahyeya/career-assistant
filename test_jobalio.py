import json

from jobalio_service import (
    search_jobalio_jobs,
    get_jobalio_job_detail,
    get_jobalio_job_details
)


print("[테스트 1. 공공기관 채용공고 검색]")

result = search_jobalio_jobs(
    ncsCdLst="R600020",
    ongoingYn="Y",
    pageNo=1,
    numOfRows=20
)

print(json.dumps(
    {
        key: value
        for key, value in result.items()
        if key != "jobs"
    },
    ensure_ascii=False,
    indent=2
))

assert result["status"] == "success"

jobs = result["jobs"]

assert len(jobs) > 0

for job in jobs:

    print(
        f"- {job['job_id']} | "
        f"{job['company']} | "
        f"{job['title']}"
    )

print("[테스트 1 성공]")


print("\n[테스트 2. 단일 상세 조회]")

job_id = int(jobs[0]["job_id"])

detail = get_jobalio_job_detail(job_id)

print(json.dumps(
    detail,
    ensure_ascii=False,
    indent=2
))

assert detail["status"] == "success"
assert int(detail["job_id"]) == job_id

print("[테스트 2 성공]")


print("\n[테스트 3. 일괄 상세 조회]")

job_ids = [
    int(job["job_id"])
    for job in jobs[:3]
]

batch = get_jobalio_job_details(job_ids)

print(json.dumps(
    {
        key: value
        for key, value in batch.items()
        if key != "jobs"
    },
    ensure_ascii=False,
    indent=2
))

assert batch["status"] == "success"

assert batch["success_count"] == len(
    set(job_ids)
)

print("[테스트 3 성공]")


print("\n[테스트 4. 빈 배열 처리]")

empty = get_jobalio_job_details([])

assert empty["status"] == "empty"
assert empty["jobs"] == []

print("[테스트 4 성공]")


print("\n[전체 JOB-ALIO 테스트 성공]")
