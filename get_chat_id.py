"""
그룹 채팅 ID를 확인하기 위한 도우미 스크립트.

사용법:
1. 텔레그램에서 봇을 예약방(그룹)에 초대한다.
2. 그 그룹방에서 아무 메시지나 하나 보낸다. (예: "안녕")
3. 이 스크립트를 실행한다: python get_chat_id.py
4. 출력된 chat id를 .env 파일의 TELEGRAM_GROUP_CHAT_ID 에 넣는다.
"""

import requests

from config import BOT_TOKEN


def main() -> None:
    if not BOT_TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN이 설정되어 있지 않습니다. .env 파일을 확인해 주세요.")

    resp = requests.get(f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates", timeout=10)
    resp.raise_for_status()
    updates = resp.json().get("result", [])

    if not updates:
        print("최근 메시지가 없습니다. 그룹방에서 메시지를 하나 보낸 뒤 다시 실행해 주세요.")
        return

    seen = set()
    for update in updates:
        message = update.get("message") or update.get("channel_post")
        if not message:
            continue
        chat = message["chat"]
        key = (chat["id"], chat.get("title") or chat.get("username") or chat.get("type"))
        if key in seen:
            continue
        seen.add(key)
        print(f"chat_id={chat['id']}  type={chat['type']}  name={key[1]}")


if __name__ == "__main__":
    main()
