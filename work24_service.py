import os
import xml.etree.ElementTree as ET

from datetime import datetime
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import HTTPError, URLError


BASE_URL = (
    "https://www.work24.go.kr/cm/openApi/call/wk/"
)

LIST_ENDPOINT = "callOpenApiSvcInfo210L21.do"


def get_api_key():

    api_key = os.getenv("WORK24_RECRUIT_API_KEY")

    if not api_key:
        raise RuntimeError(
            "고용24 채용정보 API 인증키가 설정되지 않았습니다."
        )

    return api_key


def format_date(value):

    if not value:
        return None

    try:
        return datetime.strptime(
            value, "%Y%m%d"
        ).strftime("%Y-%m-%d")

    except ValueError:
        return None


def get_text(element, tag):

    return (element.findtext(tag) or "").strip()


def get_integer(element, tag, default=0):

    try:
        return int(get_text(element, tag))

    except ValueError:
        return default


def request_xml(endpoint, params):

    query = {
        **params,
        "authKey": get_api_key(),
        "returnType": "XML"
    }

    url = BASE_URL + endpoint + "?" + urlencode(query)

    try:
        with urlopen(url, timeout=8) as response:

            # XML 파서가 UTF-8 인코딩을 직접 처리
            return ET.fromstring(response.read())

    except HTTPError as error:
        raise RuntimeError(
            f"고용24 HTTP 요청 실패: {error.code}"
        ) from None

    except URLError as error:
        if isinstance(error.reason, TimeoutError):
            raise RuntimeError(
                "고용24 API 요청 시간 초과"
            ) from None
        raise RuntimeError(
            "고용24 서버 연결 실패"
        ) from None

    except TimeoutError:
        raise RuntimeError(
            "고용24 API 요청 시간 초과"
        ) from None

    except ET.ParseError:
        raise RuntimeError(
            "고용24 XML 응답 파싱 실패"
        ) from None


def search_work24_jobs(
    page: int = 1,
    page_size: int = 100
) -> dict:
    """고용24 공채속보 목록을 페이지 단위로 조회합니다."""

    if page < 1:
        raise ValueError("페이지 번호는 1 이상이어야 합니다.")

    if not 1 <= page_size <= 100:
        raise ValueError("조회 건수는 1~100이어야 합니다.")

    root = request_xml(
        LIST_ENDPOINT,
        {
            "callTp": "L",
            "startPage": page,
            "display": page_size
        }
    )

    if root.tag != "dhsOpenEmpInfoList":
        return {
            "source": "WORK24",
            "status": "error",
            "message": "공채속보 응답 구조가 일치하지 않습니다.",
            "jobs": []
        }

    jobs = []

    for item in root.findall("dhsOpenEmpInfo"):

        job_id = get_text(item, "empSeqno")

        if not job_id:
            continue

        jobs.append({
            "source": "WORK24",
            "job_id": job_id,
            "company": get_text(item, "empBusiNm"),
            "title": get_text(item, "empWantedTitle"),
            "company_type": get_text(item, "coClcdNm"),
            "employment_type": [
                value.strip()
                for value in get_text(
                    item, "empWantedTypeNm"
                ).split("|")
                if value.strip()
            ],
            "start_date": format_date(
                get_text(item, "empWantedStdt")
            ),
            "deadline": format_date(
                get_text(item, "empWantedEndt")
            ),
            "url": get_text(
                item, "empWantedHomepgDetail"
            ),
            "mobile_url": get_text(
                item, "empWantedMobileUrl"
            )
        })

    return {
        "source": "WORK24",
        "status": "success" if jobs else "empty",
        "total_count": get_integer(root, "total"),
        "page": get_integer(root, "startPage", page),
        "page_size": get_integer(
            root, "display", page_size
        ),
        "retrieved_count": len(jobs),
        "jobs": jobs
    }


def collect_work24_jobs(
    max_pages: int = 10,
    exclude_public: bool = True,
    ongoing_only: bool = True
) -> dict:
    """고용24 공채속보를 여러 페이지에서 수집합니다."""

    import math
    import time

    from datetime import timezone, timedelta

    if not 1 <= max_pages <= 20:
        raise ValueError(
            "최대 페이지 수는 1~20이어야 합니다."
        )

    page_size = 100

    today = datetime.now(
        timezone(timedelta(hours=9))
    ).date().isoformat()

    all_jobs = {}
    errors = []
    fetched_pages = 0

    # 첫 페이지 조회
    first_result = search_work24_jobs(
        page=1,
        page_size=page_size
    )

    if first_result["status"] == "error":
        return first_result

    total_count = first_result["total_count"]

    total_pages = math.ceil(
        total_count / page_size
    )

    target_pages = min(
        max(total_pages, 1),
        max_pages
    )

    fetched_pages += 1

    for job in first_result["jobs"]:
        all_jobs[job["job_id"]] = job

    # 나머지 페이지 조회
    for page in range(2, target_pages + 1):

        time.sleep(0.3)

        try:

            result = search_work24_jobs(
                page=page,
                page_size=page_size
            )

            if result["status"] == "error":
                errors.append({
                    "page": page,
                    "message": "API 응답 오류"
                })
                continue

            fetched_pages += 1

            for job in result["jobs"]:
                all_jobs[job["job_id"]] = job

        except Exception as error:

            errors.append({
                "page": page,
                "error_type": type(error).__name__
            })

    # 수집한 공고 필터링
    jobs = []
    excluded_public_count = 0
    excluded_date_count = 0
    unknown_date_count = 0

    for job in all_jobs.values():

        if (
            exclude_public
            and job["company_type"] == "공공기관"
        ):
            excluded_public_count += 1
            continue

        if ongoing_only:

            start = job["start_date"]
            deadline = job["deadline"]

            if (
                (start and start > today)
                or (deadline and deadline < today)
            ):
                excluded_date_count += 1
                continue

            if not start or not deadline:
                unknown_date_count += 1

        jobs.append(job)

    # 마감일이 빠른 공고부터 정렬
    jobs.sort(
        key=lambda job: (
            job["deadline"] is None,
            job["deadline"] or ""
        )
    )

    collection_complete = (
        not errors
        and fetched_pages >= max(total_pages, 1)
        and len(all_jobs) == total_count
    )

    if not collection_complete:
        status = "partial"
    elif jobs:
        status = "success"
    else:
        status = "empty"

    return {
        "source": "WORK24",
        "status": status,
        "search_date": today,
        "total_count": total_count,
        "total_pages": total_pages,
        "requested_pages": target_pages,
        "fetched_pages": fetched_pages,
        "collection_complete": collection_complete,
        "collected_count": len(all_jobs),
        "excluded_public_count": excluded_public_count,
        "excluded_date_count": excluded_date_count,
        "unknown_date_count": unknown_date_count,
        "retrieved_count": len(jobs),
        "errors": errors,
        "jobs": jobs
    }

DETAIL_ENDPOINT = "callOpenApiSvcInfo210D21.do"


def optional_text(element, tag):
    """빈 문자열을 None으로 변환합니다."""

    value = get_text(element, tag)

    return value if value else None


def split_values(value):
    """구분자로 연결된 항목을 배열로 변환합니다."""

    return [
        item.strip()
        for item in value.split("|")
        if item.strip()
    ]


def get_work24_job_detail(job_id: str) -> dict:
    """고용24 공채속보의 모집 직무와 지원 자격 및
    전형 절차 등 상세 정보를 조회합니다.
    """

    job_id = str(job_id).strip()

    if not job_id or not job_id.isdigit():
        raise ValueError(
            "유효한 공채속보 공고 ID가 필요합니다."
        )

    root = request_xml(
        DETAIL_ENDPOINT,
        {
            "callTp": "D",
            "empSeqno": job_id
        }
    )

    if root.tag != "dhsOpenEmpInfoDetailRoot":
        return {
            "source": "WORK24",
            "status": "error",
            "job_id": job_id,
            "message": "공채속보 상세 응답 구조 불일치"
        }

    returned_id = get_text(root, "empSeqno")

    if returned_id != job_id:
        return {
            "source": "WORK24",
            "status": "error",
            "job_id": job_id,
            "message": "요청한 공고 ID와 응답 ID 불일치"
        }

    # 1. 모집 직무별 상세 정보

    positions = []

    for item in root.findall(
        "./empRecrList/empRecrListInfo"
    ):

        positions.append({
            "position": optional_text(
                item, "empRecrNm"
            ),
            "responsibilities": optional_text(
                item, "jobCont"
            ),
            "career_type": split_values(
                get_text(item, "empWantedCareerNm")
            ),
            "education": split_values(
                get_text(item, "empWantedEduNm")
            ),
            "additional_requirements": optional_text(
                item, "sptCertEtc"
            ),
            "recruitment_count": optional_text(
                item, "recrPsncnt"
            ),
            "notes": optional_text(
                item, "empRecrMemoCont"
            ),
            "location": optional_text(
                item, "workRegionNm"
            )
        })

    # 2. 직종 분류

    job_categories = []

    for item in root.findall(
        "./empJobsList/empJobsListInfo"
    ):

        job_categories.append({
            "code": optional_text(
                item, "jobsCd"
            ),
            "name": optional_text(
                item, "jobsCdKorNm"
            )
        })

    # 3. 채용 전형 절차

    recruitment_process = []

    for item in root.findall(
        "./empSelsList/empSelsListInfo"
    ):

        recruitment_process.append({
            "stage": optional_text(
                item, "selsNm"
            ),
            "schedule": optional_text(
                item, "selsSchdCont"
            ),
            "description": optional_text(
                item, "selsCont"
            ),
            "notes": optional_text(
                item, "selsMemoCont"
            )
        })

    # 4. 자기소개서 문항

    self_introduction_questions = []

    for item in root.findall(
        "./empSelfintroList/empSelsListInfo"
    ):

        question = optional_text(
            item, "selfintroQstCont"
        )

        if question:
            self_introduction_questions.append(
                question
            )

    # 5. 최종 정규화 결과

    return {
        "source": "WORK24",
        "status": "success",
        "job_id": returned_id,
        "company": optional_text(
            root, "empBusiNm"
        ),
        "title": optional_text(
            root, "empWantedTitle"
        ),
        "company_type": optional_text(
            root, "coClcdNm"
        ),
        "employment_type": split_values(
            get_text(root, "empWantedTypeNm")
        ),
        "start_date": format_date(
            get_text(root, "empWantedStdt")
        ),
        "deadline": format_date(
            get_text(root, "empWantedEndt")
        ),
        "company_url": optional_text(
            root, "empWantedHomepg"
        ),
        "url": optional_text(
            root, "empWantedHomepgDetail"
        ),
        "mobile_url": optional_text(
            root, "empWantedMobileUrl"
        ),
        "positions": positions,
        "position_record_count": len(positions),
        "job_categories": job_categories,
        "qualifications": optional_text(
            root, "recrCommCont"
        ),
        "recruitment_summary": optional_text(
            root, "empnRecrSummaryCont"
        ),
        "required_documents": optional_text(
            root, "empSubmitDocCont"
        ),
        "application_method": optional_text(
            root, "empRcptMthdCont"
        ),
        "result_announcement": optional_text(
            root, "empAcptPsnAnncCont"
        ),
        "recruitment_process": recruitment_process,
        "self_introduction_questions":
            self_introduction_questions,
        "inquiry": optional_text(
            root, "inqryCont"
        ),
        "additional_notes": optional_text(
            root, "empnEtcCont"
        )
    }

def get_work24_job_details(
    job_ids: list[str]
) -> dict:
    """고용24 공채속보 후보 공고의 상세 정보를
    일괄 조회합니다. 최대 20건까지 조회합니다.
    """

    import time

    if not isinstance(job_ids, list):
        raise ValueError(
            "공고 ID는 배열로 입력해야 합니다."
        )

    valid_ids = []
    invalid_ids = []

    # 공고 ID 검증 및 중복 제거
    for value in job_ids:

        job_id = str(value).strip()

        if (
            job_id.isascii()
            and job_id.isdigit()
        ):
            if job_id not in valid_ids:
                valid_ids.append(job_id)

        else:
            invalid_ids.append(job_id)

    if len(valid_ids) > 20:
        raise ValueError(
            "상세 조회는 최대 20건까지 가능합니다."
        )

    details = []
    errors = []

    for index, job_id in enumerate(valid_ids):

        if index > 0:
            time.sleep(0.3)

        try:

            result = get_work24_job_detail(
                job_id=job_id
            )

            if result.get("status") == "success":

                details.append(result)

            else:

                errors.append({
                    "job_id": job_id,
                    "message": result.get(
                        "message",
                        "상세 조회 실패"
                    )
                })

        except Exception as error:

            errors.append({
                "job_id": job_id,
                "error_type": type(error).__name__
            })

    # 전체 실행 상태 판별
    if not valid_ids:

        status = (
            "error" if invalid_ids else "empty"
        )

    elif not details:

        status = "error"

    elif errors or invalid_ids:

        status = "partial"

    else:

        status = "success"

    return {
        "source": "WORK24",
        "status": status,
        "requested_count": len(job_ids),
        "unique_valid_count": len(valid_ids),
        "success_count": len(details),
        "failed_count": len(errors),
        "invalid_count": len(invalid_ids),
        "invalid_ids": invalid_ids,
        "requested_ids": valid_ids,
        "successful_ids": [
            job["job_id"]
            for job in details
        ],
        "errors": errors,
        "jobs": details
    }
