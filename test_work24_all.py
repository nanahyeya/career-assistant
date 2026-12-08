import json

from work24_service import collect_work24_jobs


result = collect_work24_jobs(
    max_pages=10,
    exclude_public=True,
    ongoing_only=True
)

print("[전체 공채속보 수집 결과]")

summary = {
    key: value
    for key, value in result.items()
    if key != "jobs"
}

print(
    json.dumps(
        summary,
        ensure_ascii=False,
        indent=2
    )
)

jobs = result.get("jobs", [])

print("\n[수집 공고 목록]")

for index, job in enumerate(jobs, start=1):

    print(
        f"{index}. [{job['job_id']}] "
        f"{job['company']} | "
        f"{job['title']} | "
        f"{job['deadline']}"
    )

assert result["status"] == "success"

assert len(jobs) == result["retrieved_count"]

job_ids = [
    job["job_id"]
    for job in jobs
]

assert len(job_ids) == len(set(job_ids))

assert all(
    job["company_type"] != "공공기관"
    for job in jobs
)

assert result["collection_complete"]

print("\n[전체 수집 테스트 성공]")
