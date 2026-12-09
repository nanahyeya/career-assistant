import json
import math
import hashlib

from datetime import datetime, timezone, timedelta

from work24_service import (
    search_work24_jobs,
    get_work24_job_detail
)

from jobalio_service import (
    search_jobalio_jobs,
    get_jobalio_job_detail
)


MAX_RESPONSE_CHARS = 4000

WORK24_LIST_FIELDS = (
    "job_id",
    "company",
    "title",
    "company_type",
    "employment_type",
    "deadline"
)

JOBALIO_LIST_FIELDS = (
    "job_id",
    "company",
    "title",
    "job_category",
    "employment_type",
    "career_type",
    "location",
    "education",
    "deadline"
)


def serialize(data):
    """응답 크기 계산에 사용할 JSON 직렬화 방식."""

    return json.dumps(
        data,
        ensure_ascii=False,
        separators=(",", ":")
    )


def response_size(data):
    return len(serialize(data))


def validate_batch_input(page, page_size, offset):

    if page < 1:
        raise ValueError("페이지 번호는 1 이상이어야 합니다.")

    if not 1 <= page_size <= 20:
        raise ValueError("페이지 크기는 1~20이어야 합니다.")

    if not 0 <= offset <= page_size:
        raise ValueError("유효하지 않은 offset입니다.")


def compact_job(job, fields):
    """1차 평가에 필요한 필드만 반환합니다."""

    return {
        field: job.get(field)
        for field in fields
    }


def build_batch(
    source,
    result,
    jobs,
    page,
    page_size,
    offset,
    excluded_public_count=0,
    excluded_date_count=0,
    unknown_date_count=0
):

    total_count = result.get("total_count")

    if not isinstance(total_count, int) or total_count < 0:
        raise RuntimeError("전체 공고 수를 확인할 수 없습니다.")

    total_pages = math.ceil(total_count / page_size)

    if offset > len(jobs):
        raise ValueError("현재 공고 배열 범위를 초과한 offset입니다.")

    expected_count = min(
        page_size,
        max(total_count - (page - 1) * page_size, 0)
    )

    source_count = len(result.get("jobs", []))

    page_count_matches = (
        source_count == expected_count
    )

    response = {
        "source": source,
        "status": "success",
        "total_count": total_count,
        "total_pages": total_pages,
        "page": page,
        "page_size": page_size,
        "offset": offset,
        "source_page_count": source_count,
        "page_eligible_count": len(jobs),
        "page_count_matches": page_count_matches,
        "excluded_public_count": excluded_public_count,
        "excluded_date_count": excluded_date_count,
        "unknown_date_count": unknown_date_count,
        "retrieved_count": 0,
        "page_complete": False,
        "has_more": True,
        "next_page": page,
        "next_offset": offset,
        "jobs": []
    }

    cursor = offset

    while cursor < len(jobs):

        candidate = jobs[cursor]

        response["jobs"].append(candidate)
        response["retrieved_count"] = len(response["jobs"])
        response["next_offset"] = cursor + 1

        # MCP의 추가 직렬화에 대비해 여유 확보
        if response_size(response) > MAX_RESPONSE_CHARS - 200:

            response["jobs"].pop()
            response["retrieved_count"] = len(response["jobs"])
            response["next_offset"] = cursor

            break

        cursor += 1

    if cursor == offset and cursor < len(jobs):

        raise RuntimeError(
            "단일 공고의 핵심 정보가 응답 크기 제한을 초과합니다."
        )

    response["page_complete"] = cursor == len(jobs)

    if response["page_complete"]:

        if page < total_pages:

            response["has_more"] = True
            response["next_page"] = page + 1
            response["next_offset"] = 0

        else:

            response["has_more"] = False
            response["next_page"] = None
            response["next_offset"] = None

    else:

        response["has_more"] = True
        response["next_page"] = page
        response["next_offset"] = cursor

    if not page_count_matches:
        response["status"] = "partial"

    elif not response["jobs"]:
        response["status"] = "empty"

    if response_size(response) > MAX_RESPONSE_CHARS:

        raise RuntimeError(
            "목록 응답 크기 제한을 초과했습니다."
        )

    return response


def search_work24_job_batch(
    page: int = 1,
    page_size: int = 10,
    offset: int = 0,
    exclude_public: bool = True,
    ongoing_only: bool = True
) -> dict:
    """고용24 공채속보를 경량화하여 반환합니다."""

    validate_batch_input(page, page_size, offset)

    result = search_work24_jobs(
        page=page,
        page_size=page_size
    )

    if result.get("status") == "error":

        return {
            "source": "WORK24",
            "status": "error",
            "page": page,
            "message": "고용24 목록 조회 실패",
            "jobs": []
        }

    today = datetime.now(
        timezone(timedelta(hours=9))
    ).date().isoformat()

    jobs = []

    excluded_public_count = 0
    excluded_date_count = 0
    unknown_date_count = 0

    for job in result.get("jobs", []):

        if (
            exclude_public
            and job.get("company_type") == "공공기관"
        ):

            excluded_public_count += 1
            continue

        if ongoing_only:

            start = job.get("start_date")
            deadline = job.get("deadline")

            if (
                (start and start > today)
                or (deadline and deadline < today)
            ):

                excluded_date_count += 1
                continue

            if not start or not deadline:
                unknown_date_count += 1

        jobs.append(
            compact_job(job, WORK24_LIST_FIELDS)
        )

    return build_batch(
        source="WORK24",
        result=result,
        jobs=jobs,
        page=page,
        page_size=page_size,
        offset=offset,
        excluded_public_count=excluded_public_count,
        excluded_date_count=excluded_date_count,
        unknown_date_count=unknown_date_count
    )


def search_jobalio_job_batch(
    ncsCdLst: str = "",
    hireTypeLst: str = "",
    recrutSe: str = "",
    acbgCondLst: str = "",
    workRgnLst: str = "",
    recrutPbancTtl: str = "",
    ongoingYn: str = "Y",
    page: int = 1,
    page_size: int = 10,
    offset: int = 0
) -> dict:
    """JOB-ALIO 공고의 핵심 목록 정보를 반환합니다."""

    validate_batch_input(page, page_size, offset)

    result = search_jobalio_jobs(
        ncsCdLst=ncsCdLst,
        hireTypeLst=hireTypeLst,
        recrutSe=recrutSe,
        acbgCondLst=acbgCondLst,
        workRgnLst=workRgnLst,
        recrutPbancTtl=recrutPbancTtl,
        ongoingYn=ongoingYn,
        pageNo=page,
        numOfRows=page_size
    )

    if result.get("status") == "error":

        return {
            "source": "JOB-ALIO",
            "status": "error",
            "page": page,
            "message": "JOB-ALIO 목록 조회 실패",
            "jobs": []
        }

    jobs = [
        compact_job(job, JOBALIO_LIST_FIELDS)
        for job in result.get("jobs", [])
    ]

    return build_batch(
        source="JOB-ALIO",
        result=result,
        jobs=jobs,
        page=page,
        page_size=page_size,
        offset=offset
    )


def build_detail_chunk(
    source,
    detail,
    offset,
    expected_revision=""
):
    """상세 정보 원문을 유실 없이 분할 반환합니다."""

    if detail.get("status") != "success":

        return {
            "source": source,
            "status": "error",
            "job_id": detail.get("job_id"),
            "message": "상세 공고 조회 실패"
        }

    raw_text = serialize(detail)

    revision = hashlib.sha256(
        raw_text.encode("utf-8")
    ).hexdigest()

    if expected_revision and expected_revision != revision:

        return {
            "source": source,
            "status": "changed",
            "job_id": detail.get("job_id"),
            "message": "공고 내용이 변경됐습니다. 처음부터 다시 조회하세요."
        }

    if not 0 <= offset <= len(raw_text):

        raise ValueError(
            "상세 조회 offset이 유효하지 않습니다."
        )

    response = {
        "source": source,
        "status": "success",
        "job_id": detail.get("job_id"),
        "company": detail.get("company"),
        "revision": revision,
        "offset": offset,
        "total_chars": len(raw_text),
        "chunk_text": "",
        "has_more": True,
        "next_offset": offset
    }

    # JSON 안에 문자열을 넣을 때 발생하는
    # 추가 이스케이프 문자까지 크기에 반영합니다.
    low = 0

    high = min(
        len(raw_text) - offset,
        MAX_RESPONSE_CHARS
    )

    best_length = 0

    while low <= high:

        middle = (low + high) // 2

        response["chunk_text"] = raw_text[
            offset:offset + middle
        ]

        response["next_offset"] = offset + middle

        if response_size(response) <= MAX_RESPONSE_CHARS - 200:

            best_length = middle
            low = middle + 1

        else:

            high = middle - 1

    end = offset + best_length

    if end == offset and offset < len(raw_text):

        raise RuntimeError(
            "상세 데이터 분할에 실패했습니다."
        )

    response["chunk_text"] = raw_text[offset:end]
    response["has_more"] = end < len(raw_text)
    response["next_offset"] = (
        end if response["has_more"] else None
    )

    if response_size(response) > MAX_RESPONSE_CHARS:

        raise RuntimeError(
            "상세 응답 크기 제한을 초과했습니다."
        )

    return response


def get_work24_detail_chunk(
    job_id: str,
    offset: int = 0,
    expected_revision: str = ""
) -> dict:
    """고용24 상세 공고 원문을 분할 조회합니다."""

    detail = get_work24_job_detail(job_id)

    return build_detail_chunk(
        source="WORK24",
        detail=detail,
        offset=offset,
        expected_revision=expected_revision
    )


def get_jobalio_detail_chunk(
    job_id: int,
    offset: int = 0,
    expected_revision: str = ""
) -> dict:
    """JOB-ALIO 상세 공고 원문을 분할 조회합니다."""

    detail = get_jobalio_job_detail(job_id)

    return build_detail_chunk(
        source="JOB-ALIO",
        detail=detail,
        offset=offset,
        expected_revision=expected_revision
    )

