import os
import re
import json
import time

from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import HTTPError, URLError


BASE_URL = "https://apis.data.go.kr/1051000/recruitment"

FIELD_MAP = {
    "job_id": "recrutPblntSn",
    "company": "instNm",
    "title": "recrutPbancTtl",
    "job_category": "ncsCdNmLst",
    "employment_type": "hireTypeNmLst",
    "career_type": "recrutSeNm",
    "location": "workRgnNmLst",
    "education": "acbgCondNmLst",
    "recruitment_count": "recrutNope",
    "start_date": "pbancBgngYmd",
    "deadline": "pbancEndYmd",
    "remaining_days": "decimalDay",
    "qualifications": "aplyQlfcCn",
    "disqualifications": "disqlfcRsn",
    "preferred_qualifications": "prefCn",
    "recruitment_process": "scrnprcdrMthdExpln",
    "ongoing": "ongoingYn",
    "url": "srcUrl"
}


def get_api_key():

    api_key = os.getenv("JOBALIO_API_KEY")

    if not api_key:
        raise RuntimeError(
            "JOB-ALIO API 인증키가 설정되지 않았습니다."
        )

    return api_key


def request_json(endpoint, params):

    if endpoint not in ("list", "detail"):
        raise ValueError("허용되지 않은 API 경로입니다.")

    query = {
        **params,
        "serviceKey": get_api_key(),
        "resultType": "json"
    }

    url = (
        f"{BASE_URL}/{endpoint}?"
        + urlencode(query)
    )

    try:
        with urlopen(url, timeout=8) as response:
            data = json.loads(response.read())

    except HTTPError as error:
        raise RuntimeError(
            f"JOB-ALIO HTTP 요청 실패: {error.code}"
        ) from None

    except URLError as error:
        if isinstance(error.reason, TimeoutError):
            raise RuntimeError(
                "JOB-ALIO API 요청 시간 초과"
            ) from None
        raise RuntimeError(
            "JOB-ALIO 서버 연결 실패"
        ) from None

    except TimeoutError:
        raise RuntimeError(
            "JOB-ALIO API 요청 시간 초과"
        ) from None

    except (ValueError, UnicodeDecodeError):
        raise RuntimeError(
            "JOB-ALIO JSON 응답 파싱 실패"
        ) from None

    if not isinstance(data, dict):
        raise RuntimeError(
            "JOB-ALIO 응답 구조 오류"
        )

    if str(data.get("resultCode")) != "200":
        raise RuntimeError(
            "JOB-ALIO API 응답 오류"
        )

    return data


def normalize_job(item):

    job = {
        "source": "JOB-ALIO"
    }

    for field, original in FIELD_MAP.items():
        job[field] = item.get(original)

    return job


def validate_codes(value, pattern, field):

    value = value.strip()

    if not value:
        return ""

    codes = [
        code.strip()
        for code in value.split(",")
    ]

    if len(codes) > 30:
        raise ValueError(
            f"{field}: 코드 개수 초과"
        )

    if not all(
        re.fullmatch(pattern, code)
        for code in codes
    ):
        raise ValueError(
            f"{field}: 코드 형식 오류"
        )

    return ",".join(dict.fromkeys(codes))


def search_jobalio_jobs(
    ncsCdLst: str = "",
    hireTypeLst: str = "",
    recrutSe: str = "",
    acbgCondLst: str = "",
    workRgnLst: str = "",
    recrutPbancTtl: str = "",
    ongoingYn: str = "Y",
    pageNo: int = 1,
    numOfRows: int = 20
) -> dict:
    """JOB-ALIO 공공기관 채용공고를 검색합니다."""

    if pageNo < 1:
        raise ValueError(
            "페이지 번호는 1 이상이어야 합니다."
        )

    if not 1 <= numOfRows <= 100:
        raise ValueError(
            "조회 건수는 1~100으로 제한합니다."
        )

    if ongoingYn not in ("", "Y", "N"):
        raise ValueError(
            "진행 여부는 Y, N 또는 빈 값이어야 합니다."
        )

    if len(recrutPbancTtl) > 100:
        raise ValueError(
            "검색어가 너무 깁니다."
        )

    params = {
        "pageNo": pageNo,
        "numOfRows": numOfRows,
        "ongoingYn": ongoingYn,
        "ncsCdLst": validate_codes(
            ncsCdLst,
            r"R6000[0-9]{2}",
            "ncsCdLst"
        ),
        "hireTypeLst": validate_codes(
            hireTypeLst,
            r"R10[1-7]0",
            "hireTypeLst"
        ),
        "recrutSe": validate_codes(
            recrutSe,
            r"R20[1-3]0",
            "recrutSe"
        ),
        "acbgCondLst": validate_codes(
            acbgCondLst,
            r"R70[1-7]0",
            "acbgCondLst"
        ),
        "workRgnLst": validate_codes(
            workRgnLst,
            r"R[0-9]{4,6}",
            "workRgnLst"
        ),
        "recrutPbancTtl": recrutPbancTtl.strip()
    }

    params = {
        key: value
        for key, value in params.items()
        if value != ""
    }

    data = request_json("list", params)

    items = data.get("result")

    if items is None and str(
        data.get("totalCount")
    ) == "0":
        items = []

    if not isinstance(items, list):
        raise RuntimeError(
            "채용공고 목록 응답 구조 불일치"
        )

    jobs = [
        normalize_job(item)
        for item in items
        if isinstance(item, dict)
        and item.get("recrutPblntSn") is not None
    ]

    total_count = int(
        data.get("totalCount", len(items))
    )

    return {
        "source": "JOB-ALIO",
        "status": "success" if jobs else "empty",
        "total_count": total_count,
        "retrieved_count": len(jobs),
        "page": pageNo,
        "page_size": numOfRows,
        "collection_complete": (
            pageNo == 1
            and len(jobs) == total_count
        ),
        "jobs": jobs
    }


def get_jobalio_job_detail(
    job_id: int
) -> dict:
    """공공기관 채용공고 상세 정보를 조회합니다."""

    if job_id <= 0:
        raise ValueError(
            "유효한 공고 ID가 필요합니다."
        )

    data = request_json(
        "detail",
        {
            "sn": job_id
        }
    )

    item = data.get("result")

    if not isinstance(item, dict):
        return {
            "source": "JOB-ALIO",
            "status": "error",
            "job_id": job_id,
            "message": "상세 공고 응답 구조 불일치"
        }

    if str(item.get("recrutPblntSn")) != str(job_id):
        return {
            "source": "JOB-ALIO",
            "status": "error",
            "job_id": job_id,
            "message": "공고 ID 불일치"
        }

    job = normalize_job(item)

    steps = item.get("steps") or []
    files = item.get("files") or []

    positions = [
        step["recrutPbancTtl"]
        for step in steps
        if isinstance(step, dict)
        and step.get("recrutPbancTtl")
    ]

    return {
        **job,
        "status": "success",
        "positions": list(dict.fromkeys(positions)),
        "recruitment_steps": steps,
        "attachments": files
    }


def get_jobalio_job_details(
    job_ids: list[int]
) -> dict:
    """후보 공공기관 채용공고의 상세 정보를
    최대 20건까지 일괄 조회합니다.
    """

    valid_ids = []
    invalid_count = 0

    for job_id in job_ids:

        if (
            type(job_id) is int
            and job_id > 0
        ):
            if job_id not in valid_ids:
                valid_ids.append(job_id)
        else:
            invalid_count += 1

    if len(valid_ids) > 20:
        raise ValueError(
            "최대 20건까지 조회할 수 있습니다."
        )

    jobs = []
    errors = []

    for index, job_id in enumerate(valid_ids):

        if index > 0:
            time.sleep(0.3)

        try:
            result = get_jobalio_job_detail(
                job_id
            )

            if result["status"] == "success":
                jobs.append(result)
            else:
                errors.append({
                    "job_id": job_id,
                    "message": result.get("message")
                })

        except Exception as error:
            errors.append({
                "job_id": job_id,
                "error_type": type(error).__name__
            })

    if not valid_ids:
        result_status = (
            "error" if invalid_count else "empty"
        )

    elif not jobs:
        result_status = "error"

    elif errors or invalid_count:
        result_status = "partial"

    else:
        result_status = "success"

    return {
        "source": "JOB-ALIO",
        "status": result_status,
        "requested_count": len(job_ids),
        "unique_valid_count": len(valid_ids),
        "success_count": len(jobs),
        "failed_count": len(errors),
        "invalid_count": invalid_count,
        "successful_ids": [
            job["job_id"] for job in jobs
        ],
        "errors": errors,
        "jobs": jobs
    }
