"""Encode and decode the mixed heating circuit's REMKO curves."""

from dataclasses import dataclass
import re
import struct

# The first reference is fixed by the controller. The second is read from the
# configured heating or cooling design outdoor temperature.
CURVE_REFERENCE_IDS = {"1146": "1250", "2271": "1388"}
CURVE_LIVE_REGISTERS = {"live_outdoor_temperature": "5032", "live_flow_target": "5035"}
CURVE_POINT_LIMITS = {
    "1146": ((15.0, 35.0), (20.0, 90.0)),
    "2271": ((15.0, 35.0), (5.0, 25.0)),
}
CURVE_STEP = 0.5


def curve_point_key(register_name: str, index: int) -> str:
    """Return the stable entity key for a point in the shared register."""
    return f"{register_name}_{'start' if index == 0 else 'end'}"


@dataclass(frozen=True)
class TemperatureCurve:
    """A complete curve in the controller's wire units."""

    start: int
    end: int
    return_at_end: int
    exponent: int

    @classmethod
    def from_wire(cls, reg_id: str, value: str) -> "TemperatureCurve | None":
        """Read a valid curve without treating invalid messages as setpoints."""
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-fA-F]{16}", value):
            return None

        exponent, return_at_end, end, start = struct.unpack(">4h", bytes.fromhex(value))
        (start_min, start_max), (end_min, end_max) = CURVE_POINT_LIMITS[reg_id]
        if not (start_min <= start / 10 <= start_max and end_min <= end / 10 <= end_max):
            return None

        return cls(start, end, return_at_end, exponent)

    def to_wire(self) -> str:
        """Serialize the derived fields followed by the two editable points."""
        raw = struct.pack(">4h", self.exponent, self.return_at_end, self.end, self.start)
        return raw.hex().upper()

    def with_point(self, reg_id: str, point: int, value: float) -> "TemperatureCurve":
        """Replace one point and recalculate the curve as the controller UI does."""
        lower, upper = CURVE_POINT_LIMITS[reg_id][point]
        if not lower <= value <= upper or value / CURVE_STEP % 1:
            raise ValueError(
                f"Enter a temperature from {lower:g} to {upper:g} °C in 0.5 °C steps."
            )

        raw_value = round(value * 10)
        start = raw_value if point == 0 else self.start
        end = self.end if point == 0 else raw_value
        if reg_id == "2271":
            return TemperatureCurve(start, end, min(350, max(70, end + 30)), 100)

        degrees = end / 10
        return_at_end = int(10 * (degrees - (0.175 * degrees + 3.5)))
        exponent = int(
            100
            * (
                -0.445691
                + 0.0853006 * degrees
                - 0.00166865 * degrees**2
                + 1.67111e-5 * degrees**3
                - 8.59587e-8 * degrees**4
                + 1.81621e-10 * degrees**5
            )
        )
        return TemperatureCurve(
            start, end, min(700, max(100, return_at_end)), min(140, max(100, exponent))
        )
