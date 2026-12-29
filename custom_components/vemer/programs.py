"""Convert programs between the Vemer API and a week of 7 days by 24 hours."""

from .api import Json

LEVELS = ("T1", "T2", "T3")
DAYS = 7
HOURS = 24

type Week = list[list[str]]


def week_from_program(program: Json) -> Week | None:
    """Return the levels by day and hour; None if they do not fit the grid."""
    details = program.get("Details") or []
    if any(detail.get("vlOffset") for detail in details):
        return None
    slots = {
        (detail["cdGiorno"], detail["vlOra"]): detail["cdTSetPoint"]
        for detail in details
    }
    expected = {(day, hour) for day in range(1, DAYS + 1) for hour in range(HOURS)}
    if slots.keys() != expected or not set(slots.values()) <= set(LEVELS):
        return None
    return [[slots[day, hour] for hour in range(HOURS)] for day in range(1, DAYS + 1)]


def program_with_week(program: Json, week: Week) -> Json:
    """Copy the program with a new schedule."""
    details = [
        {"cdGiorno": day, "vlOra": hour, "vlOffset": 0, "cdTSetPoint": level}
        for day, levels in enumerate(week, 1)
        for hour, level in enumerate(levels)
    ]
    return {**program, "Details": details}
