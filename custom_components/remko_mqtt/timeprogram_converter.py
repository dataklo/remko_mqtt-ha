"""Module for Remko MQTT timeprogram conversion."""

import logging
import re

_LOGGER = logging.getLogger(__name__)


# 15-Minutes slots per day
SLOTS_PER_DAY = 96
SLOTS_PER_HOUR = 4


# Remko-internal order of weekdays
DAYS_REMKO = ["Sa", "Fr", "Di", "Mi", "Do", "Mo", "So"]
REMKO_WEEKDAYS = ["sat", "fri", "tue", "wed", "thu", "mon", "sun"]
# Smart-Control orders HK1 bytes from Sunday through Saturday before reversing them on the wire.
HK1_WIRE_WEEKDAYS = ("sat", "fri", "thu", "wed", "tue", "mon", "sun")
HK1_TIMEPROGRAM_REGISTERS = frozenset({"1784", "1943", "1944"})
_QUARTER_HOUR = re.compile(r"(?:[01][0-9]|2[0-3]):(?:00|15|30|45)")


# Weekday order for simplified time program
WEEKDAY_ORDER = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


# Mapping weekdays → Remko-Byte-Index
WEEKDAY_TO_REMKO_INDEX = {
    "sat": 0,
    "fri": 1,
    "tue": 2,
    "wed": 3,
    "thu": 4,
    "mon": 5,
    "sun": 6,
}


class RemkoTimeProgramConverter:
    """Converter for Remko timeprograms between hex strings and dict representations."""

    @staticmethod
    def hex_to_timeprogram(hex_string: str, *, weekdays=REMKO_WEEKDAYS) -> dict:
        """Convert a 168-character hex string into a timeprogram dict."""
        if not hex_string or len(hex_string) != 168:
            _LOGGER.error(
                "Invalid hex length: %s", len(hex_string) if hex_string else 0
            )
            return RemkoTimeProgramConverter._create_empty_timeprogram()

        try:
            timeprogram = RemkoTimeProgramConverter._create_empty_timeprogram()

            for day_idx, weekday in enumerate(weekdays):
                day_hex = hex_string[day_idx * 24 : (day_idx + 1) * 24]

                # Reverse the hex string for this day (read from right to left)
                day_hex_reversed = day_hex[::-1]

                bit_string = ""
                for hex_char in day_hex_reversed:
                    nibble_val = int(hex_char, 16)
                    bits = format(nibble_val, "04b")
                    # Also reverse the bits within each nibble
                    bits_reversed = bits[::-1]
                    bit_string += bits_reversed

                timeslots = RemkoTimeProgramConverter._find_timeslots(bit_string)
                timeprogram[weekday]["timeslots"] = timeslots

        except (ValueError, KeyError, IndexError) as err:
            _LOGGER.error("Error converting hex to time program: %s", err)
            return RemkoTimeProgramConverter._create_empty_timeprogram()
        else:
            return timeprogram

    @staticmethod
    def timeprogram_to_hex(timeprogram: dict) -> str | None:
        """Convert a timeprogram dict into a 168-character hex string."""
        if not timeprogram or not isinstance(timeprogram, dict):
            return None

        try:
            return RemkoTimeProgramConverter._encode_days(timeprogram, REMKO_WEEKDAYS)
        except (ValueError, KeyError, TypeError, AttributeError) as err:
            _LOGGER.error("Error converting time program to hex: %s", err)
            return None

    @staticmethod
    def encode_hk1_changes(current: dict, changes: dict) -> str:
        """Validate changed days and encode the resulting complete HK1 program."""
        if not isinstance(changes, dict) or not changes or changes.keys() - set(WEEKDAY_ORDER):
            raise ValueError("Provide at least one weekday (mon through sun).")

        updated = dict(current)
        for day, data in changes.items():
            slots = data.get("timeslots") if isinstance(data, dict) else None
            if not isinstance(slots, list):
                raise ValueError(f"{day}: timeslots must be a list.")
            timeslots = []
            for slot in slots:
                if not isinstance(slot, dict) or not isinstance(slot.get("on"), bool):
                    raise ValueError(f"{day}: each time slot must specify on or off.")
                start = slot.get("start")
                stop = slot.get("stop")
                if stop == "00:00":
                    stop = "24:00"
                if not (
                    isinstance(start, str)
                    and _QUARTER_HOUR.fullmatch(start)
                    and isinstance(stop, str)
                    and (stop == "24:00" or _QUARTER_HOUR.fullmatch(stop))
                    and stop > start
                ):
                    raise ValueError(f"{day}: use ordered times in 15-minute increments.")
                timeslots.append({"start": start, "stop": stop, "on": slot["on"]})
            updated[day] = {"timeslots": timeslots}

        return RemkoTimeProgramConverter._encode_days(updated, HK1_WIRE_WEEKDAYS)

    @staticmethod
    def _encode_days(timeprogram: dict, weekdays) -> str:
        """Encode each day with its first quarter-hour in the lowest bit."""
        blocks = []
        for day in weekdays:
            bits = 0
            for slot in timeprogram.get(day, {}).get("timeslots", []):
                if not slot.get("on", False):
                    continue
                start = RemkoTimeProgramConverter._time_to_slot(slot.get("start", "00:00"))
                stop = (
                    RemkoTimeProgramConverter._time_to_slot(slot.get("stop", "00:00"))
                    or SLOTS_PER_DAY
                )
                if start >= stop:
                    raise ValueError(f"{day}: stop time must follow the start time.")
                bits |= ((1 << (stop - start)) - 1) << start
            blocks.append(f"{bits:024X}")
        return "".join(blocks)

    @staticmethod
    def _find_timeslots(bit_string: str) -> list[dict]:
        """Parse bit string into a list of timeslot dictionaries."""
        timeslots = []
        in_timeslot = False
        start_slot = 0

        for i, bit in enumerate(bit_string):
            if bit == "1" and not in_timeslot:
                start_slot = i
                in_timeslot = True
            elif bit == "0" and in_timeslot:
                end_slot = i
                in_timeslot = False

                start_time = RemkoTimeProgramConverter._slot_to_time(start_slot)
                stop_time = RemkoTimeProgramConverter._slot_to_time(end_slot)

                timeslots.append({"start": start_time, "stop": stop_time, "on": True})

        if in_timeslot:
            end_slot = SLOTS_PER_DAY
            start_time = RemkoTimeProgramConverter._slot_to_time(start_slot)
            stop_time = RemkoTimeProgramConverter._slot_to_time(end_slot)

            timeslots.append({"start": start_time, "stop": stop_time, "on": True})

        return timeslots

    @staticmethod
    def _slot_to_time(slot: int) -> str:
        """Format a slot boundary, including 24:00 at the end of the day."""
        hours, quarters = divmod(slot, SLOTS_PER_HOUR)
        return f"{hours:02d}:{quarters * 15:02d}"

    @staticmethod
    def _time_to_slot(time_str: str) -> int:
        """Parse a quarter-hour boundary from 00:00 through 24:00."""
        if time_str == "24:00":
            return SLOTS_PER_DAY
        hours, minutes = map(int, time_str.split(":"))
        if not 0 <= hours < 24 or minutes not in (0, 15, 30, 45):
            raise ValueError(f"Invalid quarter-hour boundary: {time_str}")
        return hours * SLOTS_PER_HOUR + minutes // 15

    @staticmethod
    def _create_empty_timeprogram() -> dict:
        """Create an empty timeprogram structure with all days initialized."""
        return {
            "mon": {"timeslots": []},
            "tue": {"timeslots": []},
            "wed": {"timeslots": []},
            "thu": {"timeslots": []},
            "fri": {"timeslots": []},
            "sat": {"timeslots": []},
            "sun": {"timeslots": []},
        }
