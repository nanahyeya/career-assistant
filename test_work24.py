import json

from work24_service import search_work24_jobs


result = search_work24_jobs(
    page=1,
    page_size=5
)

print("[고용24 공채속보 조회 테스트]")

print(
    json.dumps(
        result,
        ensure_ascii=False,
        indent=2
    )
)

assert result["status"] == "success"
assert len(result["jobs"]) == result["retrieved_count"]
assert result["retrieved_count"] > 0

for job in result["jobs"]:

    assert isinstance(job["job_id"], str)
    assert job["company"]
    assert job["title"]
    assert isinstance(job["employment_type"], list)

print("\n[테스트 성공]")
