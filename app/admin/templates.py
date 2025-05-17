import json
from datetime import datetime, date, timezone, timedelta
from zoneinfo import ZoneInfo
from babel.dates import format_datetime, format_date

from fastapi.templating import Jinja2Templates


MOSCOW = ZoneInfo("Europe/Moscow")
RU_LOCALE = "ru"


def localtime(
        value: datetime | date | None,
        tz: str | ZoneInfo = MOSCOW,
        locale: str = RU_LOCALE,
        today_word: str = "сегодня",
        yesterday_word: str = "вчера",
        err_placeholder: str = "--",
) -> str:
    """
    {{ ts|localtime }}
    """
    try:
        if value is None:
            raise ValueError("empty")

        tzinfo = ZoneInfo(tz) if isinstance(tz, str) else tz

        if isinstance(value, date) and not isinstance(value, datetime):
            dt = datetime.combine(value, datetime.min.time(), timezone.utc)
            date_only = True
        else:
            dt = value
            date_only = False

        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        dt = dt.astimezone(tzinfo)
        now = datetime.now(tzinfo)

        # today / yesterday: 16:36 / вчера, 16:36
        if dt.date() == now.date():
            return today_word if date_only else dt.strftime("%H:%M")

        if dt.date() == (now - timedelta(days=1)).date():
            if date_only:
                return yesterday_word
            return f"{yesterday_word}, {dt.strftime('%H:%M')}"

        if dt.year == now.year:
            # current year: 12 января, 16:36
            if date_only:
                return format_date(dt, "d MMMM", locale=locale)
            return format_datetime(dt, "d MMMM, HH:mm", locale=locale)

        # 4. past years: 12 января 2024, 16:36
        if date_only:
            return format_date(dt, "d MMMM y", locale=locale)
        return format_datetime(dt, "d MMMM y, HH:mm", locale=locale)
    except Exception:
        return err_placeholder


def prettyjson(value, indent=2):
    return json.dumps(value, indent=indent, ensure_ascii=False)


templates = Jinja2Templates(directory="app/templates")
templates.env.filters["localtime"] = localtime
templates.env.filters["fromjson"] = json.loads
templates.env.filters["prettyjson"] = prettyjson
