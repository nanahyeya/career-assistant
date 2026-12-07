from sheets_service import (
    read_rows,
    append_row,
    now_kst
)


def save_job(
    source: str,
    job_id: str,
    company: str,
    position: str,
    employment_type: str = "",
    location: str = "",
    deadline: str = "",
    url: str = "",
    match_status: str = "",
    match_reason: str = ""
):
    source = source.strip().upper()
    job_id = str(job_id).strip()
    company = company.strip()
    position = position.strip()

    if not all([
        source, job_id, company, position
    ]):
        raise ValueError("필수 공고 정보가 누락됐습니다.")

    rows = read_rows("Jobs")

    # 동일 출처, 공고 ID, 모집 직무 중복 확인
    for row in rows:
        if (
            row["source"] == source
            and str(row["job_id"]) == job_id
            and row["position"] == position
        ):
            return {
                "status": "already_exists",
                "job": row
            }

    record = {
        "source": source,
        "job_id": job_id,
        "company": company,
        "position": position,
        "employment_type": employment_type,
        "location": location,
        "deadline": deadline,
        "url": url,
        "match_status": match_status,
        "match_reason": match_reason,
        "discovered_at": now_kst()
    }

    append_row("Jobs", record)

    return {
        "status": "created",
        "job": record
    }


def get_jobs():
    rows = read_rows("Jobs")

    return {
        "status": "success",
        "count": len(rows),
        "jobs": rows
    }
