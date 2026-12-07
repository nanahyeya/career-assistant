import json
import hashlib
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path

from googleapiclient.errors import HttpError

from google_client import get_calendar
from application_service import get_application
from sheets_service import read_rows, upsert_row


BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"

KST = timezone(timedelta(hours=9))

EVENT_TYPES = {
    "APPLICATION_DEADLINE",
    "DOCUMENT_RESULT",
    "ASSESSMENT",
    "CODING_TEST",
    "INTERVIEW",
    "RESPONSE_DEADLINE",
    "FINAL_RESULT",
    "OTHER"
}


def get_calendar_id():

    calendar_id = os.getenv(
        "GOOGLE_CALENDAR_ID"
    )

    if calendar_id:
        return calendar_id

    config = json.loads(
        CONFIG_PATH.read_text(encoding="utf-8")
    )

    return config.get("calendar_id", "primary")



def parse_datetime(value):
    dt = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if dt.tzinfo is None:
        raise ValueError(
            "시간대가 포함된 ISO 8601 형식이 필요합니다."
        )

    return dt.astimezone(KST)


def get_schedules(application_id=None):
    rows = read_rows("Schedules")

    if application_id is not None:
        rows = [
            row for row in rows
            if row["application_id"] == application_id
        ]

    return {
        "status": "success",
        "count": len(rows),
        "schedules": rows
    }


def create_calendar_event(
    application_id: str,
    event_type: str,
    title: str,
    start_datetime: str,
    end_datetime: str,
    location: str = "",
    source_message_id: str = ""
):

    application = get_application(application_id)

    if not application:
        raise ValueError(
            "등록되지 않은 지원 내역입니다."
        )

    if event_type not in EVENT_TYPES:
        raise ValueError(
            "허용되지 않은 일정 유형입니다."
        )

    if not title.strip():
        raise ValueError("일정 제목이 필요합니다.")

    start = parse_datetime(start_datetime)
    end = parse_datetime(end_datetime)

    if end <= start:
        raise ValueError(
            "종료 시간은 시작 시간보다 늦어야 합니다."
        )

    start_iso = start.isoformat(timespec="seconds")
    end_iso = end.isoformat(timespec="seconds")

    # 동일 지원 내역, 유형, 시작 시각으로
    # 일정의 고유 식별자 생성
    unique_key = (
        f"{application_id}|"
        f"{event_type}|"
        f"{start_iso}"
    )

    schedule_id = hashlib.sha256(
        unique_key.encode("utf-8")
    ).hexdigest()

    calendar_event_id = "ca" + schedule_id

    service = get_calendar()
    calendar_id = get_calendar_id()

    # Calendar에 이미 등록된 일정인지 확인
    existing_event = None

    try:
        existing_event = service.events().get(
            calendarId=calendar_id,
            eventId=calendar_event_id
        ).execute()

    except HttpError as error:
        if error.resp.status != 404:
            raise

    if existing_event:
        if existing_event.get("status") == "cancelled":
            raise ValueError(
                "취소된 일정입니다. 사용자 확인이 필요합니다."
            )

        existing_start = parse_datetime(
            existing_event["start"]["dateTime"]
        )

        existing_end = parse_datetime(
            existing_event["end"]["dateTime"]
        )

        if (
            existing_start != start
            or existing_end != end
            or existing_event.get("summary") != title
            or existing_event.get("location", "") != location
        ):
            return {
                "status": "needs_review",
                "reason": "기존 일정과 새로운 정보가 다릅니다.",
                "calendar_event_id": calendar_event_id
            }

        event = existing_event
        result_status = "already_exists"

    else:
        event_body = {
            "id": calendar_event_id,
            "summary": title,
            "location": location,
            "description": (
                "Career Assistant 등록 일정\n"
                f"기업: {application['company']}\n"
                f"직무: {application['position']}\n"
                f"일정 유형: {event_type}"
            ),
            "start": {
                "dateTime": start_iso,
                "timeZone": "Asia/Seoul"
            },
            "end": {
                "dateTime": end_iso,
                "timeZone": "Asia/Seoul"
            },
            "reminders": {
                "useDefault": False,
                "overrides": [
                    {
                        "method": "popup",
                        "minutes": 1440
                    },
                    {
                        "method": "popup",
                        "minutes": 60
                    }
                ]
            }
        }

        try:
            event = service.events().insert(
                calendarId=calendar_id,
                body=event_body,
                sendUpdates="none"
            ).execute()

            result_status = "created"

        except HttpError as error:
            if error.resp.status == 409:
                return {
                    "status": "retry_required",
                    "reason": "동일 일정 ID가 이미 존재합니다."
                }

            raise

    # Calendar 등록 이후 Sheets에 기록
    record = {
        "schedule_id": schedule_id,
        "application_id": application_id,
        "event_type": event_type,
        "title": title,
        "start_datetime": start_iso,
        "end_datetime": end_iso,
        "location": location,
        "timezone": "Asia/Seoul",
        "calendar_event_id": event["id"],
        "status": "REGISTERED",
        "source_message_id": source_message_id
    }

    upsert_row(
        "Schedules",
        "schedule_id",
        record
    )

    return {
        "status": result_status,
        "schedule": record,
        "calendar_url": event.get("htmlLink", "")
    }
