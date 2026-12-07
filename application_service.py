import uuid

from sheets_service import (
    read_rows,
    upsert_row,
    now_kst
)


APPLICATION_STATUSES = {
    "INTERESTED",
    "APPLIED",
    "DOCUMENT_PASSED",
    "ASSESSMENT_PENDING",
    "ASSESSMENT_PASSED",
    "INTERVIEW_PENDING",
    "INTERVIEW_PASSED",
    "FINAL_PASSED",
    "REJECTED",
    "WITHDRAWN"
}


def validate_status(status):
    if status not in APPLICATION_STATUSES:
        raise ValueError(
            f"허용되지 않은 지원 상태: {status}"
        )


def get_applications(status=None):
    rows = read_rows("Applications")

    if status is not None:
        validate_status(status)

        rows = [
            row for row in rows
            if row["status"] == status
        ]

    return {
        "status": "success",
        "count": len(rows),
        "applications": rows
    }


def get_application(application_id):
    rows = read_rows("Applications")

    for row in rows:
        if row["application_id"] == application_id:
            return row

    return None


def add_application(
    source: str,
    job_id: str,
    company: str,
    position: str,
    deadline: str = "",
    url: str = "",
    notes: str = ""
):
    if not all([
        source.strip(),
        str(job_id).strip(),
        company.strip(),
        position.strip()
    ]):
        raise ValueError(
            "채용 출처, 공고 ID, 기업명, 직무명이 필요합니다."
        )

    source = source.strip().upper()
    job_id = str(job_id).strip()
    company = company.strip()
    position = position.strip()

    # 동일 공고 내 서로 다른 직무를 구분
    unique_key = (
        f"{source}|{job_id}|{position}"
    )

    application_id = str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            unique_key
        )
    )

    existing = get_application(application_id)

    if existing:
        return {
            "status": "already_exists",
            "application": existing
        }

    record = {
        "application_id": application_id,
        "source": source,
        "job_id": job_id,
        "company": company,
        "position": position,
        "status": "INTERESTED",
        "deadline": deadline,
        "applied_at": "",
        "next_action": "채용공고 확인 및 지원 준비",
        "updated_at": now_kst(),
        "url": url,
        "notes": notes
    }

    result = upsert_row(
        "Applications",
        "application_id",
        record
    )

    return {
        **result,
        "application": record
    }


def update_application(
    application_id: str,
    status: str = None,
    next_action: str = None,
    notes: str = None,
    applied_at: str = None
):
    existing = get_application(application_id)

    if not existing:
        return {
            "status": "not_found",
            "application_id": application_id
        }

    record = {
        "application_id": application_id,
        "updated_at": now_kst()
    }

    if status is not None:
        validate_status(status)
        record["status"] = status

    if applied_at is not None:
        record["applied_at"] = applied_at

    if next_action is not None:
        record["next_action"] = next_action

    if notes is not None:
        record["notes"] = notes

    result = upsert_row(
        "Applications",
        "application_id",
        record
    )

    return {
        **result,
        "application": get_application(
            application_id
        )
    }
