import re
from datetime import date, datetime, timedelta


class ParseError(ValueError):
    pass


_DATE_FULL_RE = re.compile(r"(\d{4})[-./](\d{1,2})[-./](\d{1,2})")
_DATE_SHORT_RE = re.compile(r"^(\d{1,2})[-./](\d{1,2})$")
_TIME_RANGE_RE = re.compile(
    r"(\d{1,2})\s*[:시]\s*(\d{2})?\s*[-~]\s*(\d{1,2})\s*[:시]\s*(\d{2})?"
)


def parse_headcount(text: str) -> int:
    digits = re.sub(r"[^0-9]", "", text)
    if not digits:
        raise ParseError("숫자로 입력해 주세요. 예: 4 또는 4명")
    value = int(digits)
    if value <= 0:
        raise ParseError("1명 이상으로 입력해 주세요.")
    return value


def parse_date(text: str, today: date | None = None) -> date:
    today = today or date.today()
    text = text.strip()

    m = _DATE_FULL_RE.search(text)
    if m:
        year, month, day = (int(g) for g in m.groups())
        try:
            return date(year, month, day)
        except ValueError as exc:
            raise ParseError("날짜가 올바르지 않습니다.") from exc

    m = _DATE_SHORT_RE.match(text)
    if m:
        month, day = (int(g) for g in m.groups())
        try:
            candidate = date(today.year, month, day)
        except ValueError as exc:
            raise ParseError("날짜가 올바르지 않습니다.") from exc
        # 이미 한참 지난 날짜라면 내년으로 간주한다.
        if candidate < today - timedelta(days=30):
            candidate = date(today.year + 1, month, day)
        return candidate

    raise ParseError(
        "날짜 형식을 인식할 수 없습니다. 예: 9/18, 9.18, 2026-09-18"
    )


def parse_time_range(text: str):
    m = _TIME_RANGE_RE.search(text)
    if not m:
        raise ParseError(
            "시간 형식을 인식할 수 없습니다. 예: 10:30-12:00, 15:50~17:40"
        )
    sh, sm, eh, em = m.groups()
    start_h, end_h = int(sh), int(eh)
    start_m, end_m = int(sm or 0), int(em or 0)
    if not (0 <= start_h <= 23 and 0 <= end_h <= 23 and 0 <= start_m <= 59 and 0 <= end_m <= 59):
        raise ParseError("시간 범위가 올바르지 않습니다.")
    return (start_h, start_m), (end_h, end_m)


def combine(day: date, start_time, end_time):
    start_dt = datetime(day.year, day.month, day.day, *start_time)
    end_dt = datetime(day.year, day.month, day.day, *end_time)
    if end_dt <= start_dt:
        raise ParseError("종료 시간은 시작 시간보다 늦어야 합니다.")
    return start_dt, end_dt
