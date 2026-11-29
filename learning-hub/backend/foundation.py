"""Foundation unit identification shared by practice and readiness."""
import re


def is_foundation_unit(unit):
    if not isinstance(unit, dict):
        return False
    uid = unit.get("id")
    if isinstance(uid, str):
        value = uid.strip().casefold()
        if not value or value == "unit-0-foundations":
            return True
        match = re.fullmatch(r"(?:u|unit[-_\s]*)?0*(\d+)(?:\s*[:·]\s*.*)?", value)
        if match and int(match.group(1)) == 0:
            return True
    elif uid is not None:
        return True
    return str(unit.get("number", "")).strip() == "0"
