"""Answer current-time questions from the OS clock with explicit timezone conversion."""
import re
from datetime import datetime, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests

_ZONES = {
    "bangalore": "Asia/Kolkata", "bengaluru": "Asia/Kolkata",
    "india": "Asia/Kolkata", "ist": "Asia/Kolkata", "mumbai": "Asia/Kolkata",
    "delhi": "Asia/Kolkata", "new delhi": "Asia/Kolkata", "kolkata": "Asia/Kolkata",
    "chennai": "Asia/Kolkata", "hyderabad": "Asia/Kolkata", "pune": "Asia/Kolkata",
    "utc": "UTC", "gmt": "UTC", "london": "Europe/London",
    "new york": "America/New_York", "tokyo": "Asia/Tokyo",
    "dubai": "Asia/Dubai", "singapore": "Asia/Singapore",
}
_QUESTION = re.compile(
    r"(?:(?:what(?:'s| is)|what|tell me|give me|show me|check) (?:the )?"
    r"(?:(?:current|local|exact) )?(?:time|timing)(?: is it)?|"
    r"(?:(?:current|local|exact) )?time|what time is it)"
    r"(?:\s+(?:right )?now)?"
    r"(?:\s*(?:in|for|at)\s+(.+)|[,.?]\s*(.+))?", re.I
)


@lru_cache(maxsize=64)
def _zone(city):
    key = city.casefold()
    if key in _ZONES:
        return _ZONES[key]
    if "/" in city:
        return city
    from riko.info import _geocode

    place = _geocode(city)
    return place.get("timezone") if place else None


def reply(text):
    command = re.sub(r"^(?:please\s+|(?:can|could|would) you\s+)", "", text.strip(), flags=re.I)
    command = command.replace("’", "'").rstrip(" .!?")
    match = _QUESTION.fullmatch(command)
    city = (match[1] or match[2] or "").strip(" ,.!?") if match else ""
    if not match:
        # "Time in Bangalore" and "Bangalore time" are common short voice commands.
        match = re.fullmatch(r"time (?:in|for|at) (.+)|(.+?) (?:current |local )?time", command, re.I)
        if not match:
            return None
        city = (match[1] or match[2]).strip(" ,.!?")
    city = re.sub(r"\s+(?:right now|now|please)$", "", city, flags=re.I)
    now = datetime.now(timezone.utc)
    if not city or city.casefold() in {"here", "my location", "my city", "local", "your location"}:
        local = now.astimezone()
        label = "locally"
    else:
        try:
            zone = _zone(city)
            if not zone:
                return f"I couldn't identify the timezone for {city}, senpai. Try a city and country."
            local = now.astimezone(ZoneInfo(zone))
        except (requests.RequestException, ZoneInfoNotFoundError, ValueError, KeyError, TypeError):
            return f"I couldn't verify the timezone for {city}, senpai. Try again or ask for local time."
        label = "in " + city.title()
    offset = local.strftime("%z")
    offset = offset[:3] + ":" + offset[3:]
    return (f"It's {local.strftime('%I:%M %p')} {label} on {local.strftime('%A, %d %B %Y')} "
            f"(UTC{offset}), senpai.")
