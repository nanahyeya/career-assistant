import base64
import re

from datetime import datetime, timedelta, timezone
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser

from google_client import get_gmail
from sheets_service import (
    read_rows,
    upsert_row,
    now_kst
)


KST = timezone(timedelta(hours=9))

RECRUITMENT_KEYWORDS = [
    "채용",
    "입사지원",
    "지원서",
    "지원 완료",
    "접수 완료",
    "합격",
    "불합격",
    "서류전형",
    "필기전형",
    "면접",
    "코딩테스트",
    "인적성",
    "역량검사",
    "인턴십",
    "전형 결과",
    "recruitment",
    "application",
    "interview",
    "assessment",
    "coding test"
]


class HTMLTextParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.text = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1

        elif tag in ("br", "p", "div", "tr", "li"):
            self.text.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden - 1)

        elif tag in ("p", "div", "tr", "li"):
            self.text.append("\n")

    def handle_data(self, data):
        if self.hidden == 0:
            self.text.append(data)

    def get_text(self):
        return "".join(self.text)


def html_to_text(content):
    parser = HTMLTextParser()
    parser.feed(content)

    return parser.get_text()


def clean_text(text):
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def parse_email(message):

    raw = message["raw"]

    decoded = base64.urlsafe_b64decode(
        raw + "=" * (-len(raw) % 4)
    )

    mail = BytesParser(
        policy=policy.default
    ).parsebytes(decoded)

    body_part = mail.get_body(
        preferencelist=("plain", "html")
    )

    body = ""

    if body_part is not None:

        content = body_part.get_content()

        if body_part.get_content_type() == "text/html":
            body = html_to_text(content)
        else:
            body = content

    received_at = datetime.fromtimestamp(
        int(message["internalDate"]) / 1000,
        tz=KST
    ).isoformat(timespec="seconds")

    body = clean_text(body)

    return {
        "message_id": message["id"],
        "thread_id": message["threadId"],
        "sender": str(mail.get("From", "")),
        "subject": str(mail.get("Subject", "")),
        "received_at": received_at,
        "body": body[:12000],
        "body_truncated": len(body) > 12000
    }


def get_processed_message_ids():

    rows = read_rows("EmailLogs")

    return {
        row["message_id"]
        for row in rows
        if row["processing_status"] in {
            "PROCESSED",
            "IGNORED"
        }
    }


def get_recruitment_emails(
    days: int = 30,
    max_results: int = 20,
    unprocessed_only: bool = True
):

    days = min(max(int(days), 1), 365)
    max_results = min(max(int(max_results), 1), 50)

    service = get_gmail()

    keywords = " ".join(
        f'"{keyword}"'
        for keyword in RECRUITMENT_KEYWORDS
    )

    query = (
        f"newer_than:{days}d "
        f"-in:sent -in:drafts "
        + "{" + keywords + "}"
    )

    processed_ids = (
        get_processed_message_ids()
        if unprocessed_only
        else set()
    )

    emails = []
    page_token = None
    scanned_count = 0

    while len(emails) < max_results:

        response = (
            service.users()
            .messages()
            .list(
                userId="me",
                q=query,
                maxResults=100,
                pageToken=page_token
            )
            .execute()
        )

        messages = response.get("messages", [])

        for item in messages:

            message_id = item["id"]
            scanned_count += 1

            if message_id in processed_ids:
                continue

            message = (
                service.users()
                .messages()
                .get(
                    userId="me",
                    id=message_id,
                    format="raw"
                )
                .execute()
            )

            emails.append(parse_email(message))

            if len(emails) >= max_results:
                break

        page_token = response.get("nextPageToken")

        if not page_token:
            break

    emails.sort(
        key=lambda item: item["received_at"],
        reverse=True
    )

    return {
        "status": "success",
        "search_days": days,
        "scanned_count": scanned_count,
        "count": len(emails),
        "emails": emails
    }


def save_email_log(
    message_id: str,
    application_id: str = "",
    sender: str = "",
    subject: str = "",
    received_at: str = "",
    classification: str = "",
    processing_status: str = "PROCESSED"
):

    if processing_status not in {
        "PROCESSED",
        "IGNORED",
        "NEEDS_REVIEW",
        "ERROR"
    }:
        raise ValueError("허용되지 않은 처리 상태입니다.")

    record = {
        "message_id": message_id,
        "application_id": application_id,
        "sender": sender,
        "subject": subject,
        "received_at": received_at,
        "classification": classification,
        "processed_at": now_kst(),
        "processing_status": processing_status
    }

    return upsert_row(
        "EmailLogs",
        "message_id",
        record
    )
