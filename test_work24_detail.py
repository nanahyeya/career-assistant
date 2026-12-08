import json

from work24_service import get_work24_job_detail


test_ids = [
    "188000",  # 캐논코리아
    "187555"   # 롯데이노베이트
]


for job_id in test_ids:

    result = get_work24_job_detail(job_id)

    print(f"\n[공고 상세 조회: {job_id}]")

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2
        )
    )

    assert result["status"] == "success"
    assert result["job_id"] == job_id
    assert result["company"]
    assert result["title"]

    assert isinstance(
        result["positions"], list
    )

    assert len(result["positions"]) > 0

    assert isinstance(
        result["recruitment_process"], list
    )

    assert isinstance(
        result["self_introduction_questions"], list
    )

    print("\n[상세 조회 테스트 성공]")


print("\n[전체 상세 조회 테스트 성공]")
