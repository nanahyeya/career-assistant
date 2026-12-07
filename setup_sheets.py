import json
from pathlib import Path
from google_client import get_sheets

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"

SCHEMA = {
    "UserProfile": [
        "user_id",
        "profile_json",
        "updated_at"
    ],

    "Jobs": [
        "source",
        "job_id",
        "company",
        "position",
        "employment_type",
        "location",
        "deadline",
        "url",
        "match_status",
        "match_reason",
        "discovered_at"
    ],

    "Applications": [
        "application_id",
        "source",
        "job_id",
        "company",
        "position",
        "status",
        "deadline",
        "applied_at",
        "next_action",
        "updated_at",
        "url",
        "notes"
    ],

    "EmailLogs": [
        "message_id",
        "application_id",
        "sender",
        "subject",
        "received_at",
        "classification",
        "processed_at",
        "processing_status"
    ],

    "Schedules": [
        "schedule_id",
        "application_id",
        "event_type",
        "title",
        "start_datetime",
        "end_datetime",
        "location",
        "timezone",
        "calendar_event_id",
        "status",
        "source_message_id"
    ]
}


def main():
    if CONFIG_PATH.exists():
        print("config.json이 이미 존재합니다.")
        print("중복 데이터베이스 생성을 방지하기 위해 종료합니다.")
        return

    service = get_sheets()

    body = {
        "properties": {
            "title": "Career Assistant DB",
            "locale": "ko_KR",
            "timeZone": "Asia/Seoul"
        },
        "sheets": [
            {
                "properties": {
                    "title": name,
                    "gridProperties": {
                        "frozenRowCount": 1
                    }
                }
            }
            for name in SCHEMA
        ]
    }

    spreadsheet = service.spreadsheets().create(
        body=body
    ).execute()

    spreadsheet_id = spreadsheet["spreadsheetId"]

    config = {
        "spreadsheet_id": spreadsheet_id,
        "timezone": "Asia/Seoul",
        "calendar_id": "primary"
    }

    CONFIG_PATH.write_text(
        json.dumps(config, indent=2),
        encoding="utf-8"
    )

    # 각 시트의 컬럼명 입력
    data = [
        {
            "range": f"{name}!A1",
            "values": [columns]
        }
        for name, columns in SCHEMA.items()
    ]

    service.spreadsheets().values().batchUpdate(
        spreadsheetId=spreadsheet_id,
        body={
            "valueInputOption": "RAW",
            "data": data
        }
    ).execute()

    # 실제 읽기 테스트
    result = service.spreadsheets().values().batchGet(
        spreadsheetId=spreadsheet_id,
        ranges=[
            f"{name}!1:1"
            for name in SCHEMA
        ]
    ).execute()

    print("\n[Career Assistant DB 생성 완료]")

    for item in result["valueRanges"]:
        print(item["range"])
        print(item.get("values", []))

    print("\nGoogle Sheets 읽기/쓰기 성공")
    print("config.json 저장 완료")
    print("\n스프레드시트 주소:")
    print(spreadsheet["spreadsheetUrl"])


if __name__ == "__main__":
    main()
