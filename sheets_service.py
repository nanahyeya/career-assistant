import json
from pathlib import Path
from datetime import datetime, timezone, timedelta
import os
from google_client import get_sheets

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"

KST = timezone(timedelta(hours=9))

ALLOWED_SHEETS = {
    "UserProfile",
    "Jobs",
    "Applications",
    "EmailLogs",
    "Schedules"
}


def now_kst():
    return datetime.now(KST).isoformat(timespec="seconds")


def get_spreadsheet_id():

    spreadsheet_id = os.getenv(
        "GOOGLE_SPREADSHEET_ID"
    )

    if spreadsheet_id:
        return spreadsheet_id

    config = json.loads(
        CONFIG_PATH.read_text(encoding="utf-8")
    )

    return config["spreadsheet_id"]



def validate_sheet(sheet_name):
    if sheet_name not in ALLOWED_SHEETS:
        raise ValueError("허용되지 않은 시트입니다.")


def read_rows(sheet_name):
    validate_sheet(sheet_name)

    service = get_sheets()

    result = service.spreadsheets().values().get(
        spreadsheetId=get_spreadsheet_id(),
        range=f"{sheet_name}!A1:Z"
    ).execute()

    values = result.get("values", [])

    if not values:
        return []

    headers = values[0]
    rows = []

    for row in values[1:]:
        padded = row + [""] * (len(headers) - len(row))
        rows.append(dict(zip(headers, padded)))

    return rows


def append_row(sheet_name, record):
    validate_sheet(sheet_name)

    service = get_sheets()
    spreadsheet_id = get_spreadsheet_id()

    result = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"{sheet_name}!1:1"
    ).execute()

    headers = result["values"][0]

    unknown_fields = set(record) - set(headers)

    if unknown_fields:
        raise ValueError(
            f"등록되지 않은 필드: {unknown_fields}"
        )

    row = [record.get(key, "") for key in headers]

    service.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id,
        range=f"{sheet_name}!A1",
        valueInputOption="RAW",
        insertDataOption="INSERT_ROWS",
        body={"values": [row]}
    ).execute()


def upsert_row(sheet_name, key_field, record):
    validate_sheet(sheet_name)

    service = get_sheets()
    spreadsheet_id = get_spreadsheet_id()

    result = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"{sheet_name}!A1:Z"
    ).execute()

    values = result.get("values", [])

    if not values:
        raise RuntimeError("시트 헤더가 없습니다.")

    headers = values[0]

    if key_field not in headers:
        raise ValueError("존재하지 않는 식별자입니다.")

    if key_field not in record or not record[key_field]:
        raise ValueError("식별자 값이 필요합니다.")

    unknown_fields = set(record) - set(headers)

    if unknown_fields:
        raise ValueError(
            f"등록되지 않은 필드: {unknown_fields}"
        )

    key_index = headers.index(key_field)
    key_value = str(record[key_field])

    for row_number, row in enumerate(values[1:], start=2):
        padded = row + [""] * (len(headers) - len(row))

        if str(padded[key_index]) == key_value:
            existing = dict(zip(headers, padded))
            existing.update(record)

            updated = [
                existing.get(key, "")
                for key in headers
            ]

            service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range=f"{sheet_name}!A{row_number}",
                valueInputOption="RAW",
                body={"values": [updated]}
            ).execute()

            return {"status": "updated"}

    append_row(sheet_name, record)

    return {"status": "created"}
