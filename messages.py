from datetime import datetime

from config import COMPANY_NAME

WEEKDAYS_KR = ["월", "화", "수", "목", "금", "토", "일"]


def format_date_range(start_dt: datetime, end_dt: datetime) -> str:
    weekday = WEEKDAYS_KR[start_dt.weekday()]
    date_str = f"{start_dt.month}.{start_dt.day}({weekday})"
    time_str = f"{start_dt.strftime('%H:%M')}-{end_dt.strftime('%H:%M')}"
    return f"{date_str} {time_str}"


def format_reservation_message(
    requester: str,
    phone: str,
    headcount: int,
    start_dt: datetime,
    end_dt: datetime,
    room: str,
    purpose: str,
    note: str,
) -> str:
    note_str = note if note else "-"
    return (
        f"■{COMPANY_NAME} 시설사용신청서\n\n"
        f"○신청인: {requester}\n"
        f"○연락처: {phone}\n"
        f"○사용인원: {headcount}명\n"
        f"○사용일시: {format_date_range(start_dt, end_dt)}\n"
        f"○사용장소: {room}\n"
        f"○사용내용: {purpose}\n"
        f"○요청사항: {note_str}\n\n"
        f"*준수사항:\n"
        f"1.사용 시 위생 및 안전관리.\n"
        f"2.시설 사용 후 청소,청결,정리,정돈.\n"
        f"3.사용 후 전원, 전등, 에어컨 등 확인"
    )


def format_conflict_message(room: str, conflicts) -> str:
    lines = [f"⚠️ '{room}' 은(는) 해당 시간에 이미 예약이 있습니다:"]
    for row in conflicts:
        start_dt = datetime.fromisoformat(row["start_dt"])
        end_dt = datetime.fromisoformat(row["end_dt"])
        lines.append(
            f"  - {format_date_range(start_dt, end_dt)} / {row['requester']} "
            f"({row['purpose']})"
        )
    lines.append("다른 시간대나 장소를 입력해 주세요.")
    return "\n".join(lines)


def format_list_item(row) -> str:
    start_dt = datetime.fromisoformat(row["start_dt"])
    end_dt = datetime.fromisoformat(row["end_dt"])
    return (
        f"#{row['id']} {format_date_range(start_dt, end_dt)}\n"
        f"  장소: {row['room']} | 신청인: {row['requester']} ({row['headcount']}명)\n"
        f"  내용: {row['purpose']}"
    )
