from gmail_service import get_recruitment_emails


print("[Gmail 채용 이메일 조회 테스트]")

result = get_recruitment_emails(
    days=30,
    max_results=10,
    unprocessed_only=True
)

assert result["status"] == "success"

print("검색 기간:", result["search_days"], "일")
print("검사한 이메일 수:", result["scanned_count"])
print("수집한 이메일 수:", result["count"])

for index, email in enumerate(
    result["emails"],
    start=1
):

    print("\n" + "=" * 50)

    print(f"[이메일 {index}]")
    print("Message ID:", email["message_id"])
    print("수신 시각:", email["received_at"])
    print("발신자:", email["sender"])
    print("제목:", email["subject"])
    print("본문 길이:", len(email["body"]))
    print("본문 잘림:", email["body_truncated"])

    print("\n본문 미리보기:")
    print(email["body"][:500])


print("\nGmail 이메일 수집 테스트 완료")
