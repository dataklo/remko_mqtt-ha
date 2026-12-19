"""Read-only WKF 120 Duo registers from Smart-Control metadata and logged data."""

from dataclasses import dataclass
from datetime import date, time
import re

from .timeprogram_converter import HK1_WIRE_WEEKDAYS, RemkoTimeProgramConverter


@dataclass(frozen=True)
class RegisterFormat:
    """The REMKO wire size and numeric scale for a family of readings."""

    size: int
    unit: str | None = None
    decimals: int = 0
    signed: bool = False
    kind: str = "number"


@dataclass(frozen=True)
class DuoReading:
    """One read-only register for the WKF 120 Duo."""

    format: RegisterFormat
    english: str
    german: str
    enabled: bool = False

    @property
    def entity_type(self) -> str:
        return "binary_sensor" if self.format.kind == "binary" else "duo_reading"


UINT8 = RegisterFormat(1)
UINT16 = RegisterFormat(2)
UINT32 = RegisterFormat(4)
PERCENT = RegisterFormat(2, "%")
TEMPERATURE = RegisterFormat(2, "°C", 1, signed=True)
TEMPERATURE_DELTA = RegisterFormat(2, "K", 1, signed=True)
FLOW = RegisterFormat(2, "l/min", 1)
ROTATION = RegisterFormat(2, "rpm")
SECONDS = RegisterFormat(2, "s")
PULSE_VOLUME = RegisterFormat(2, "ml/imp", 1)
POWER_KW = RegisterFormat(2, "kW", 1)
POWER_W = RegisterFormat(4, "W", 2)
ENERGY_PERIOD = RegisterFormat(4, "kWh", kind="energy_period")
ENERGY_FINE = RegisterFormat(4, "kWh", 4, kind="energy_period")
ENERGY_TOTAL = RegisterFormat(4, "kWh", kind="energy_total")
COP = RegisterFormat(1, "W/W", 1)
MASS = RegisterFormat(4, "kg", signed=True)
MILLISECONDS = RegisterFormat(2, "ms")
PRICE = RegisterFormat(2, "ct/kWh", 1)
RESISTANCE = RegisterFormat(2, "Ω", 1)
BINARY = RegisterFormat(1, kind="binary")
ENUM8 = RegisterFormat(1, kind="enum")
ENUM16 = RegisterFormat(2, kind="enum")
IDENTIFIER = RegisterFormat(8, kind="identifier")
MESSAGES = RegisterFormat(20, kind="messages")
CLOCK = RegisterFormat(3, kind="clock")
DATE = RegisterFormat(6, kind="date")
TIMEPROGRAM = RegisterFormat(84, kind="timeprogram")
_HEX = re.compile(r"[0-9a-fA-F]+")


def duo_reading_key(register_id: str) -> str:
    """Keep the entity identity independent of the display name and language."""
    return f"duo_register_{register_id}"


# Only MQTT-confirmed settings and selected telemetry are enabled by default.
DUO_READINGS = {
    "1014": DuoReading(ENUM8, "REMKO language", "REMKO Sprache"),
    "1098": DuoReading(
        PERCENT, "HK1 · A41 · Minimum pump speed (%)", "HK1 · A41 · Min. Pumpendrehzahl (%)", enabled=True,
    ),
    "1099": DuoReading(
        PERCENT, "HK1 · A41 · Maximum pump speed (%)", "HK1 · A41 · Max. Pumpendrehzahl (%)", enabled=True,
    ),
    "1100": DuoReading(
        TEMPERATURE_DELTA, "HK1 · Room temperature reduction", "HK1 · Raumtemperaturabsenkung", enabled=True,
    ),
    "1102": DuoReading(
        TEMPERATURE_DELTA, "HK1 · Temperature difference setpoint", "HK1 · Sollwert Temperaturdifferenz", enabled=True,
    ),
    "1148": DuoReading(ENUM8, "HK1 · Heat quantity measuring", "HK1 · Wärmemengenzählung", enabled=True),
    "1206": DuoReading(ENUM8, "HK1 · EC-1 presence", "HK1 · EC-1 Anwesenheit", enabled=True),
    "1222": DuoReading(
        TEMPERATURE, "HK1 · Alternative fixed heating setpoint", "HK1 · Alternativer Festwert Heizen", enabled=True,
    ),
    "1223": DuoReading(
        TEMPERATURE, "HK1 · Alternative maximum flow temperature", "HK1 · Alternative max. Vorlauftemperatur", enabled=True,
    ),
    "1255": DuoReading(
        BINARY, "HK1 · Temperature difference control", "HK1 · Delta-T-Regelung", enabled=True,
    ),
    "1293": DuoReading(
        TEMPERATURE, "HK1 · Maximum flow temperature", "HK1 · Maximale Vorlauftemperatur", enabled=True,
    ),
    "1387": DuoReading(FLOW, "HK1 · Manual volume flow", "HK1 · Manueller Volumenstrom", enabled=True),
    "1565": DuoReading(SECONDS, "HK1 · Mixer run time", "HK1 · Mischerlaufzeit", enabled=True),
    "1709": DuoReading(ENUM8, "HK1 · Pump type", "HK1 · Pumpentyp", enabled=True),
    "1726": DuoReading(ENUM8, "Unit of temperature", "Temperatureinheit"),
    "1727": DuoReading(ENUM8, "Decimal symbol", "Dezimaltrennzeichen"),
    "1784": DuoReading(TIMEPROGRAM, "HK1 · Time program A", "HK1 · Zeitprogramm A", enabled=True),
    "1803": DuoReading(
        ROTATION, "HK1 · A41 · Minimum pump speed (rpm)", "HK1 · A41 · Min. Pumpendrehzahl (U/min)", enabled=True,
    ),
    "1804": DuoReading(
        ROTATION, "HK1 · A41 · Maximum pump speed (rpm)", "HK1 · A41 · Max. Pumpendrehzahl (U/min)", enabled=True,
    ),
    "1853": DuoReading(
        TEMPERATURE_DELTA, "HK1 · Room temperature increase", "HK1 · Raumtemperaturerhöhung", enabled=True,
    ),
    "1913": DuoReading(
        TEMPERATURE_DELTA, "HK1 · Incremental dew point", "HK1 · Taupunktabstand", enabled=True,
    ),
    "1923": DuoReading(
        PULSE_VOLUME, "HK1 · S22 · Flow volume per pulse", "HK1 · S22 · Volumen je Impuls", enabled=True,
    ),
    "1937": DuoReading(ENUM8, "Time display format", "Zeitformat"),
    "1938": DuoReading(ENUM8, "Date format", "Datumsformat"),
    "1943": DuoReading(TIMEPROGRAM, "HK1 · Time program B", "HK1 · Zeitprogramm B", enabled=True),
    "1944": DuoReading(TIMEPROGRAM, "HK1 · Time program C", "HK1 · Zeitprogramm C", enabled=True),
    "1976": DuoReading(ENUM16, "Country", "Land"),
    "1978": DuoReading(ENUM8, "Unit of volume", "Volumeneinheit"),
    "1979": DuoReading(ENUM8, "Unit output", "Einheit Leistung"),

    "2150": DuoReading(ENUM8, "HK1 · Timeprogram function", "HK1 · Funktion Zeitprogramm", enabled=True),
    "2158": DuoReading(BINARY, "Passive cooling", "Passive Kühlung", enabled=True),
    "2193": DuoReading(
        ENUM8, "HK1 · Circuit operating mode", "HK1 · Betriebsart Heiz-/Kühlkreis", enabled=True,
    ),
    "2324": DuoReading(UINT8, "HK1 · Room sensor address", "HK1 · Raumsensor-Adresse", enabled=True),
    "2325": DuoReading(
        UINT8, "HK1 · Easy Control EC-1 address", "HK1 · Easy Control EC-1-Adresse", enabled=True,
    ),

    "3950": DuoReading(ENUM8, "Installation wizard status", "Status Installationsassistent"),

    "5026": DuoReading(UINT16, "Last changed register", "Zuletzt geändertes Register"),
    "5029": DuoReading(UINT16, "REMKO user level", "REMKO Benutzerebene"),
    "5040": DuoReading(ENUM8, "Hydraulic demand", "Hydraulik · Anforderung"),
    "5045": DuoReading(
        ROTATION, "I/O 1 · A43 · Pump speed (absolute)", "I/O 1 · A43 · Pumpendrehzahl (absolut)", enabled=True,
    ),
    "5053": DuoReading(ENUM8, "Auxiliary operating mode", "Zusätzliche aktuelle Betriebsart"),
    "5060": DuoReading(POWER_KW, "Theoretical performance", "Theoretische Leistung"),
    "5073": DuoReading(
        FLOW, "Hydraulics · Target flow rate", "Hydraulik · Soll-Volumenstrom", enabled=True,
    ),
    "5074": DuoReading(UINT16, "Web interface · Active menu", "Weboberfläche · Aktives Menü"),
    "5075": DuoReading(
        TEMPERATURE, "Unmixed circuit · Target room temperature", "Ungemischter Kreis · Raum Soll-Temperatur",
    ),
    "5081": DuoReading(
        BINARY, "Heat pump · Compressor signal S21/S23", "Wärmepumpe · Kompressorstatus S21/S23",
    ),
    "5106": DuoReading(UINT16, "Web interface · Active index", "Weboberfläche · Aktiver Index"),
    "5109": DuoReading(UINT16, "Web interface · Active register", "Weboberfläche · Aktiver Parameter"),
    "5110": DuoReading(UINT16, "Household · S26 pulse counter", "Haushalt · S26 Impulszähler"),
    "5111": DuoReading(ENERGY_PERIOD, "energy household (day)", "Energie Haushalt (Tag)"),
    "5115": DuoReading(UINT16, "Restarts of localclient", "Neustarts des Localclient"),
    "5116": DuoReading(UINT16, "Photovoltaics · S28 pulse counter", "Photovoltaik · S28 Impulszähler"),
    "5117": DuoReading(UINT8, "REMKO diagnostic register 5117", "REMKO Diagnoseregister 5117"),
    "5120": DuoReading(ENUM8, "Previous operating mode", "Vorherige Betriebsart"),
    "5121": DuoReading(
        PERCENT, "I/O 2 · A22/A23.2 · Bypass valve position", "I/O 2 · A22/A23.2 · Bypassventil-Position",
    ),
    "5134": DuoReading(BINARY, "WP 1 · Oil return", "WP 1 · Ölrückführung", enabled=True),
    "5137": DuoReading(
        TEMPERATURE, "WP 1 · Compressor temperature", "WP 1 · Verdichtertemperatur", enabled=True,
    ),
    "5161": DuoReading(BINARY, "Auxiliary compressor status", "Zusätzlicher Kompressorstatus"),
    "5170": DuoReading(PERCENT, "Cascade · Pump control signal", "Kaskade · Pumpenansteuerung"),
    "5178": DuoReading(BINARY, "WP 2 · Oil return", "WP 2 · Ölrückführung", enabled=True),
    "5182": DuoReading(IDENTIFIER, "SMT-ID", "SMT-ID"),
    "5191": DuoReading(
        TEMPERATURE_DELTA, "Heat meter · Temperature difference", "WMZ · Temperaturdifferenz", enabled=True,
    ),
    "5198": DuoReading(ENUM8, "Detected device", "Erkanntes Gerät"),
    "5208": DuoReading(
        TEMPERATURE, "WP 2 · Compressor temperature", "WP 2 · Verdichtertemperatur", enabled=True,
    ),
    "5213": DuoReading(PERCENT, "Heat pump · PID status", "Wärmepumpe · PID-Status", enabled=True),
    "5215": DuoReading(POWER_KW, "damped power heatpump", "ged. Leistung Wärmepumpe"),
    "5229": DuoReading(CLOCK, "Controller time", "Regler-Uhrzeit"),
    "5230": DuoReading(DATE, "Controller date", "Regler-Datum"),
    "5232": DuoReading(
        POWER_KW, "Hydraulics · Thermal power", "Hydraulik · Thermische Leistung", enabled=True,
    ),
    "5233": DuoReading(POWER_KW, "current power household", "aktuelle Leistung Haushalt"),
    "5283": DuoReading(MASS, "CO₂ saved", "CO₂ Einsparung"),
    "5284": DuoReading(UINT16, "Tree equivalent", "Baum-Äquivalent"),
    "5292": DuoReading(MESSAGES, "Active REMKO messages", "Aktive REMKO-Meldungen", enabled=True),
    "5293": DuoReading(ENERGY_PERIOD, "electr. energy (day)", "elektr. Energie (Tag)"),
    "5302": DuoReading(ENERGY_PERIOD, "own use (day)", "Eigenverbrauch (Tag)"),
    "5306": DuoReading(ENERGY_PERIOD, "therm. energy (day)", "therm. Energie (Tag)"),
    "5310": DuoReading(ENERGY_PERIOD, "environmental energy (day)", "Umweltenergie (Tag)"),
    "5314": DuoReading(POWER_KW, "power environmental", "Leistung Umwelt"),
    "5332": DuoReading(ENERGY_FINE, "temp. electr. energy (day)", "temp. elektr. energie (Tag)"),
    "5333": DuoReading(ENERGY_FINE, "temp. electr. energy (week)", "temp. elektr. Energie (Woche)"),
    "5334": DuoReading(ENERGY_FINE, "temp. electr. energy (month)", "temp. elektr. Energie (Monat)"),
    "5341": DuoReading(ENERGY_FINE, "temp. energy household (day)", "temp. Energie Haushalt (Tag)"),
    "5343": DuoReading(ENERGY_FINE, "temp. energy household (week)", "temp. Energie Haushalt (Woche)"),
    "5345": DuoReading(ENERGY_FINE, "temp. energy household (month)", "temp. Energie Haushalt (Monat)"),
    "5353": DuoReading(POWER_KW, "power feed in", "Leistung Einspeisung"),
    "5355": DuoReading(ENERGY_FINE, "temp. feed in (day)", "temp. Einspeisung (Tag)"),
    "5359": DuoReading(POWER_KW, "power photovoltaic", "Leistung Photovoltaik"),
    "5361": DuoReading(ENERGY_PERIOD, "photovoltaic yield (day)", "Ertrag Photovoltaik (Tag)"),
    "5362": DuoReading(ENERGY_FINE, "temp. photovoltaic yield (day)", "temp. Ertrag Photovoltaik (Tag)"),
    "5364": DuoReading(
        ENERGY_FINE, "temp. photovoltaic yield (week)", "temp. Ertrag Photovoltaik (Woche)",
    ),
    "5366": DuoReading(
        ENERGY_FINE, "temp. photovoltaic yield (month)", "temp. Ertrag Photovoltaik (Monat)",
    ),
    "5370": DuoReading(POWER_W, "temp. therm. energy (day)", "temp. therm. Energie (Tag)"),
    "5371": DuoReading(POWER_W, "temp. therm. energy (week)", "temp. therm. Energie (Woche)"),
    "5372": DuoReading(POWER_W, "temp. therm. energy (month)", "temp. therm. Energie (Monat)"),
    "5378": DuoReading(ENERGY_FINE, "temp. energy household (hour)", "temp. Energie Haushalt (Stunde)"),
    "5379": DuoReading(ENERGY_PERIOD, "energy household (hour)", "Energie Haushalt (Stunde)"),
    "5383": DuoReading(ENERGY_PERIOD, "therm. energy (hour)", "therm. Energie (Stunde)"),
    "5385": DuoReading(POWER_W, "temp. therm. energy (minute)", "temp. therm. Energie (Minute)"),
    "5388": DuoReading(ENERGY_PERIOD, "electr. energy (hour)", "elektr. Energie (Stunde)"),
    "5389": DuoReading(ENERGY_FINE, "temp. electr. energy (hour)", "temp. elektr. Energie (Stunde)"),
    "5391": DuoReading(ENERGY_FINE, "temp. feed in (hour)", "temp. Einspeisung (Stunde)"),
    "5392": DuoReading(ENERGY_PERIOD, "photovoltaic yield (hour)", "Ertrag Photovoltaik (Stunde)"),
    "5393": DuoReading(
        ENERGY_FINE, "temp. photovoltaic yield (hour)", "temp. Ertrag Photovoltaik (Stunde)",
    ),
    "5395": DuoReading(POWER_W, "temp. therm. energy (hour)", "temp. therm. Energie (Stunde)"),
    "5396": DuoReading(MILLISECONDS, "Controller cycle time", "Regler-Zykluszeit"),
    "5476": DuoReading(
        TEMPERATURE, "Hydraulics · Mixed return temperature", "Hydraulik · Gemischte Rücklauftemperatur", enabled=True,
    ),
    "5486": DuoReading(PERCENT, "HP 2 · Pump speed (relative)", "HP 2 · Pumpendrehzahl (relativ)"),
    "5496": DuoReading(ROTATION, "HP 2 · Pump speed (absolute)", "HP 2 · Pumpendrehzahl (absolut)"),
    "5509": DuoReading(UINT32, "LASTUSE · Raw register", "LASTUSE · Rohregister"),
    "5565": DuoReading(ENERGY_TOTAL, "photovoltaic yield", "Ertrag Photovoltaik"),
    "5579": DuoReading(POWER_W, "Power input · Controller status", "Leistungsaufnahme · Reglerstatus"),
    "5597": DuoReading(ENERGY_TOTAL, "energy household", "Energie Haushalt"),
    "5599": DuoReading(ENERGY_TOTAL, "own use", "Eigenverbrauch"),
    "5665": DuoReading(RESISTANCE, "Coding resistor", "Kodierwiderstand"),
    "5670": DuoReading(ENERGY_FINE, "av. photovoltaic yield (hour)", "m. Ertrag Photovoltaik (Stunde)"),
    "5671": DuoReading(ENERGY_FINE, "av. photovoltaic yield (day)", "m. Ertrag Photovoltaik (Tag)"),
    "5675": DuoReading(ENERGY_FINE, "av. feed in (hour)", "m. Einspeisung (Stunde)"),
    "5680": DuoReading(ENERGY_FINE, "av. energy household (hour)", "m. Energie Haushalt (Stunde)"),
    "5681": DuoReading(ENERGY_FINE, "av. energy household (day)", "m. Energie Haushalt (Tag)"),
    "5685": DuoReading(ENERGY_FINE, "av. electr. energy (hour)", "m. elektr. Energie (Stunde)"),
    "5686": DuoReading(ENERGY_FINE, "av. electr. energy (day)", "m. elektr. Energie (Tag)"),
    "5695": DuoReading(
        POWER_W, "REMKO average thermal power (hour)", "REMKO · Thermische Leistung (Stundenmittel)", enabled=True,
    ),
    "5696": DuoReading(POWER_W, "av. therm. power (day)", "m. therm. Leistung (Tag)"),
    "5705": DuoReading(
        POWER_W, "REMKO average thermal power (minute)", "REMKO · Thermische Leistung (Minutenmittel)", enabled=True,
    ),
    "5740": DuoReading(
        FLOW, "Hydraulics · Actual flow rate", "Hydraulik · Ist-Volumenstrom", enabled=True,
    ),
    "5741": DuoReading(
        TEMPERATURE, "Hydraulics · Mixed flow temperature", "Hydraulik · Gemischte Vorlauftemperatur", enabled=True,
    ),
    "5742": DuoReading(POWER_KW, "Cascade · Absolute power", "Kaskade · Absolute Leistung"),
    "5747": DuoReading(UINT16, "loop summa1", "loop summa1"),
    "5748": DuoReading(PRICE, "actual tariff", "aktueller Tarif"),
    "5749": DuoReading(PRICE, "future tariff", "zukünftiger Tarif"),
    "5752": DuoReading(POWER_KW, "damped power household", "ged. Leistung Haushalt"),
    "5753": DuoReading(POWER_KW, "damped power PV", "ged. Leistung PV"),
    "5755": DuoReading(POWER_KW, "damped power feed in", "ged. Leistung Einspeisung"),
    "5760": DuoReading(POWER_KW, "damped power take", "ged. Leistung Bezug"),
    "5764": DuoReading(POWER_KW, "Min. PV surplus", "Min. PV-Überschuss"),
    "5767": DuoReading(TEMPERATURE, "HK3 · Target room temperature", "HK3 · Raum Soll-Temperatur"),
    "5776": DuoReading(TEMPERATURE, "HK2 · Target room temperature", "HK2 · Raum Soll-Temperatur"),
    "5785": DuoReading(UINT16, "loop summa2", "loop summa2"),
    "5786": DuoReading(UINT16, "loop summa3", "loop summa3"),
    "5800": DuoReading(
        TEMPERATURE, "Heat pump · A44 target temperature", "Wärmepumpe · A44 Zieltemperatur",
    ),
    "5840": DuoReading(COP, "REMKO metered COP", "REMKO · Gemessene Leistungszahl", enabled=True),
    "5841": DuoReading(COP, "REMKO estimated COP", "REMKO · Theoretische Leistungszahl", enabled=True),
    "5847": DuoReading(
        BINARY, "Heat pump · Release signal A30/A33", "Wärmepumpe · Freigabesignal A30/A33",
    ),
    "5848": DuoReading(TEMPERATURE, "HK4 · Target room temperature", "HK4 · Raum Soll-Temperatur"),
    "5864": DuoReading(
        TEMPERATURE, "I/O 2 · S15.2 · Return temperature", "I/O 2 · S15.2 · Rücklauftemperatur", enabled=True,
    ),
    "5865": DuoReading(
        TEMPERATURE, "WP 2 · S07.2 · Source inlet temperature", "WP 2 · S07.2 · Eintrittstemperatur Quelle", enabled=True,
    ),
    "5956": DuoReading(BINARY, "Operating message summary flag", "Betriebsmeldung · Sammelflag"),
    "5959": DuoReading(BINARY, "RS1A communication flag", "RS1A · Kommunikationsflag"),
    "5986": DuoReading(BINARY, "PosPHCFlag", "PosPHCFlag"),
    "5988": DuoReading(BINARY, "PosDHWFlag", "PosDHWFlag"),
    "5990": DuoReading(BINARY, "PosRHCFlag", "PosRHCFlag"),
    "5998": DuoReading(UINT8, "device flag", "device flag"),
}


_LANGUAGE = {
    0: ("Deutsch", "Deutsch"),
    1: ("English", "English"),
    2: ("Francais", "Francais"),
    3: ("Italiano", "Italiano"),
    4: ("Espanol", "Espanol"),
    5: ("Portugues", "Portugues"),
    6: ("Nederlands", "Nederlands"),
    7: ("Polski", "Polski"),
    8: ("Čeština", "Čeština"),
    9: ("漢語", "漢語"),
}
_METERING = {
    0: ("deactivated", "deaktiviert"),
    1: ("without flowsensor", "manueller Volumenstrom"),
    2: ("with flowsensor", "mit Volumenstromsensor"),
}
_PRESENCE = {
    0: ("present", "anwesend"),
    1: ("absent", "abwesend"),
}
_PUMP_TYPE = {
    0: ("0-10 V", "0-10 V"),
    1: ("PWM", "PWM"),
}
_TEMPERATURE_UNIT = {
    0: ("°C", "°C"),
    1: ("°F", "°F"),
}
_DECIMAL_SEPARATOR = {
    0: ("comma", "Komma"),
    1: ("point", "Punkt"),
}
_TIME_FORMAT = {
    0: ("12h", "12h"),
    1: ("24h", "24h"),
}
_DATE_FORMAT = {
    0: ("dd.mm.yyyy", "dd.mm.yyyy"),
    1: ("yyyy-mm-dd", "yyyy-mm-dd"),
}
_COUNTRY = {
    0: ("Deutschland", "Deutschland"),
    1: ("Österreich", "Österreich"),
    2: ("Schweiz", "Schweiz"),
    3: ("United States", "United States"),
    4: ("United Kingdom", "United Kingdom"),
    5: ("Nederland", "Nederland"),
    6: ("Belgique", "Belgique"),
    7: ("Luxembourg", "Luxembourg"),
    8: ("France", "France"),
    9: ("Espana", "Espana"),
    10: ("Portugal", "Portugal"),
    11: ("Italia", "Italia"),
    12: ("Greece", "Greece"),
    13: ("Danmark", "Danmark"),
    14: ("Norge", "Norge"),
    15: ("Sverige", "Sverige"),
    16: ("Suomi", "Suomi"),
    17: ("Polska", "Polska"),
    18: ("Cesko", "Cesko"),
    19: ("Slovensko", "Slovensko"),
}
_FLOW_UNIT = {
    0: ("l/min", "l/min"),
    1: ("gal/min", "gal/min"),
}
_POWER_UNIT = {
    0: ("kW", "kW"),
    1: ("BTU", "BTU"),
}
_SCHEDULE_FUNCTION = {
    0: ("Reduction", "Absenkung"),
    1: ("Shutoff", "Abschaltung"),
}
_CIRCUIT_MODE = {
    0: ("Heating", "Heizen"),
    1: ("Cooling", "Kühlen"),
    2: ("Heating & Cooling", "Heizen & Kühlen"),
}
_INSTALLATION = {
    0: ("Not started", "Nicht gestartet"),
    1: ("Active", "Aktiv"),
    2: ("Completed", "Abgeschlossen"),
}
_DEMAND = {
    1: ("automatic", "Automatik"),
    2: ("heating", "Heizen"),
    3: ("standby", "Standby"),
    4: ("cooling", "Kühlen"),
}
_OPERATING_MODE = {
    1: ("forced off", "Störung"),
    2: ("defrosting", "Abtauung"),
    3: ("load defr. buffer", "Abtaupuffer"),
    4: ("DHW loading", "WW Puffer"),
    5: ("storage energy", "Speicherenergie"),
    6: ("heating", "Heizen"),
    7: ("cooling", "Kühlen"),
    8: ("pool heating", "Pool"),
    9: ("idle", "Umwälzung"),
    10: ("standby", "Standby"),
}
_DETECTED_DEVICE = {
    0: ("coding error", "Kodierfehler"),
    253: ("WKF 120 Duo", "WKF 120 Duo"),
}

_OPTIONS = {
    "1014": _LANGUAGE,
    "1148": _METERING,
    "1206": _PRESENCE,
    "1709": _PUMP_TYPE,
    "1726": _TEMPERATURE_UNIT,
    "1727": _DECIMAL_SEPARATOR,
    "1937": _TIME_FORMAT,
    "1938": _DATE_FORMAT,
    "1976": _COUNTRY,
    "1978": _FLOW_UNIT,
    "1979": _POWER_UNIT,
    "2150": _SCHEDULE_FUNCTION,
    "2193": _CIRCUIT_MODE,
    "3950": _INSTALLATION,
    "5040": _DEMAND,
    "5053": _OPERATING_MODE,
    "5120": _OPERATING_MODE,
    "5198": _DETECTED_DEVICE,
}


def decode_duo_reading(
    register_id: str, value: str, language: int
) -> int | float | str | date | dict | tuple[int, ...] | None:
    """Decode a REMKO read-only register using its documented byte layout."""
    fmt = DUO_READINGS[register_id].format
    if value == "":
        return "unknown" if fmt.kind == "binary" else None
    if (
        not isinstance(value, str)
        or len(value) != 2 * fmt.size
        or not _HEX.fullmatch(value)
    ):
        raise ValueError("Invalid REMKO register value")

    raw = bytes.fromhex(value)
    if fmt.kind == "binary":
        return value.upper() if raw[0] in (0, 1) else "unknown"
    if fmt.kind == "identifier":
        return value.upper()
    if fmt.kind == "timeprogram":
        return RemkoTimeProgramConverter.hex_to_timeprogram(
            value, weekdays=HK1_WIRE_WEEKDAYS
        )
    if fmt.kind == "messages":
        return tuple(
            code
            for offset in range(fmt.size - 2, -1, -2)
            if (code := int.from_bytes(raw[offset : offset + 2], "big"))
        )
    if fmt.kind == "clock":
        return time(*reversed(raw)).isoformat()
    if fmt.kind == "date":
        day, month, year = (
            int.from_bytes(raw[offset : offset + 2], "big")
            for offset in range(0, fmt.size, 2)
        )
        return date(year, month, day)

    number = int.from_bytes(raw, "big", signed=fmt.signed)
    if fmt.kind == "enum":
        labels = _OPTIONS[register_id].get(number)
        return labels[language] if labels else str(number)
    if fmt in (TEMPERATURE, TEMPERATURE_DELTA) and not -600 <= number <= 2500:
        # Among other sentinels, an absent S15.2 probe reports 300.0 °C.
        return None
    return number / 10**fmt.decimals if fmt.decimals else number
