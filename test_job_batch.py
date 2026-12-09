import json

from job_batch_service import (
    search_work24_job_batch,
    search_jobalio_job_batch,
    get_work24_detail_chunk,
    get_jobalio_detail_chunk,
    build_batch,
    response_size,
    MAX_RESPONSE_CHARS
)


def print_summary(result, excluded_fields=()):

    summary = {
        key: value
        for key, value in result.items()
        if key not in excluded_fields
    }

    print(json.dumps(
        summary,
        ensure_ascii=False,
        indent=2
    ))

    size = response_size(result)

    print("응답 크기:", size, "chars")

    assert size <= MAX_RESPONSE_CHARS


print("[테스트 1. 고용24 경량 목록 조회]")

work24 = search_work24_job_batch(
    page=1,
    page_size=10
)

print_summary(
    work24,
    excluded_fields=("jobs",)
)

assert work24["status"] in (
    "success", "empty"
)

assert work24["retrieved_count"] == len(
    work24["jobs"]
)

print("[테스트 1 성공]")


print("\n[테스트 2. JOB-ALIO 경량 목록 조회]")

jobalio = search_jobalio_job_batch(
    ncsCdLst="R600020",
    ongoingYn="Y",
    page=1,
    page_size=10
)

print_summary(
    jobalio,
    excluded_fields=("jobs",)
)

assert jobalio["status"] == "success"

assert jobalio["retrieved_count"] == len(
    jobalio["jobs"]
)

print("[테스트 2 성공]")


print("\n[테스트 3. 고용24 상세 분할 조회]")

work24_detail = get_work24_detail_chunk(
    job_id="188000"
)

print_summary(
    work24_detail,
    excluded_fields=("chunk_text",)
)

assert work24_detail["status"] == "success"

print("[테스트 3 성공]")


print("\n[테스트 4. JOB-ALIO 상세 분할 및 복원]")

job_id = int(jobalio["jobs"][0]["job_id"])

offset = 0
revision = ""
chunks = []

for index in range(100):

    chunk = get_jobalio_detail_chunk(
        job_id=job_id,
        offset=offset,
        expected_revision=revision
    )

    assert chunk["status"] == "success"
    assert response_size(chunk) <= MAX_RESPONSE_CHARS
    assert chunk["offset"] == offset

    revision = chunk["revision"]

    chunks.append(chunk["chunk_text"])

    print(
        "분할 번호:", index + 1,
        "| 응답 크기:", response_size(chunk),
        "| 다음 위치:", chunk["next_offset"]
    )

    if not chunk["has_more"]:
        break

    next_offset = chunk["next_offset"]

    assert next_offset > offset

    offset = next_offset

else:
    raise AssertionError("최대 분할 조회 횟수 초과")

combined = "".join(chunks)

assert len(combined) == chunk["total_chars"]

detail = json.loads(combined)

assert int(detail["job_id"]) == job_id
assert detail["status"] == "success"

print("전체 분할 수:", len(chunks))
print("복원된 원문 크기:", len(combined))
print("JSON 복원 성공")

print("[테스트 4 성공]")


print("\n[테스트 5. 목록 크기 초과 시 누락 방지]")

mock_jobs = [
    {
        "job_id": str(i),
        "title": "테스트 채용공고" * 100
    }
    for i in range(10)
]

mock_result = {
    "total_count": 10,
    "jobs": mock_jobs
}

offset = 0
received_ids = []

for index in range(10):

    batch = build_batch(
        source="TEST",
        result=mock_result,
        jobs=mock_jobs,
        page=1,
        page_size=10,
        offset=offset
    )

    assert response_size(batch) <= MAX_RESPONSE_CHARS

    received_ids.extend(
        job["job_id"]
        for job in batch["jobs"]
    )

    if not batch["has_more"]:
        break

    assert batch["next_page"] == 1
    assert batch["next_offset"] > offset

    offset = batch["next_offset"]

assert received_ids == [
    str(i) for i in range(10)
]

print("전체 공고 10건 누락 없이 복원")
print("[테스트 5 성공]")


print("\n[전체 경량 조회 테스트 성공]")
