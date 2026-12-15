from datetime import date
import re

# Supports ISO/Gregorian YYYY-MM-DD and the Jalali YYYY/MM/DD format used by
# the supplied Persian listing form. Dates are stored as Gregorian SQL DATE.
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

def _jalali_to_gregorian(jy, jm, jd):
    jy += 1595
    days = -355668 + 365 * jy + (jy // 33) * 8 + ((jy % 33 + 3) // 4) + jd
    if jm < 7:
        days += (jm - 1) * 31
    else:
        days += (jm - 7) * 30 + 186
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        gy += 100 * ((days - 1) // 36524)
        days = (days - 1) % 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365
    gd = days + 1
    leap = (gy % 4 == 0 and gy % 100 != 0) or gy % 400 == 0
    month_days = [0,31,29 if leap else 28,31,30,31,30,31,31,30,31,30,31]
    gm = 1
    while gm <= 12 and gd > month_days[gm]:
        gd -= month_days[gm]
        gm += 1
    return date(gy, gm, gd)

def parse_item_date(value):
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        raise ValueError("Invalid date.")
    value = value.strip().translate(_DIGITS)
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return date.fromisoformat(value)
        match = re.fullmatch(r"(\d{4})/(\d{1,2})/(\d{1,2})", value)
        if match:
            jy, jm, jd = map(int, match.groups())
            if not (1300 <= jy <= 1500) or not (1 <= jm <= 12):
                raise ValueError
            max_day = 31 if jm <= 6 else 30
            if not (1 <= jd <= max_day):
                raise ValueError
            if jm == 12 and jd == 30:
                # Validate Esfand 30 by round-tripping against the next year.
                candidate = _jalali_to_gregorian(jy, jm, jd)
                next_year = _jalali_to_gregorian(jy + 1, 1, 1)
                if (next_year - candidate).days != 1:
                    raise ValueError
            return _jalali_to_gregorian(jy, jm, jd)
    except (ValueError, OverflowError):
        raise ValueError("item_date must be a valid calendar date.")
    raise ValueError("Use YYYY-MM-DD or Jalali YYYY/MM/DD for item_date.")
