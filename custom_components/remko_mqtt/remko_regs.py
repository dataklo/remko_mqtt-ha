"""Model selection and shared translations for REMKO MQTT registers."""

from .duo_readings import DUO_READINGS, duo_reading_key
from .registers_wkf import WKF_REGISTERS
from .registers_wkf_120_duo import (
    WKF_120_DUO_MODE_VALUES,
    WKF_120_DUO_REGISTERS,
    WKF_120_DUO_SENSOR_NAMES as _WKF_120_DUO_SENSOR_NAMES,
)

WKF = "wkf"
WKF_120_DUO = "wkf_120_duo"
WSP = "wsp"

FIELD_REGID = 0
FIELD_REGTYPE = 1
FIELD_UNIT = 2
FIELD_MINVALUE = 3
FIELD_MAXVALUE = 4
FIELD_FACTOR = 5
FIELD_ACTIVE = 6


def _wsp_registers() -> dict:
    """Build the existing WSP map from WKF with its own operating-mode register."""
    registers = {}
    for name, definition in WKF_REGISTERS.items():
        if name != "main_mode":
            registers[name] = definition
        if name == "circulation_type":
            registers["main_mode"] = ("1088", "select_input", "", "", "", "", True)
    return registers


_REGISTERS_BY_MODEL = {
    WKF: WKF_REGISTERS,
    WKF_120_DUO: WKF_120_DUO_REGISTERS
    | {
        duo_reading_key(code): (
            code, reading.entity_type, reading.format.unit, "", "", "", reading.enabled
        )
        for code, reading in DUO_READINGS.items()
    },
    WSP: _wsp_registers(),
}

WKF_120_DUO_SENSOR_NAMES = _WKF_120_DUO_SENSOR_NAMES | {
    duo_reading_key(code): (reading.english, reading.german)
    for code, reading in DUO_READINGS.items()
}


def get_remko_regs(selected_model: str = WKF) -> dict:
    """Return a fresh register map for the selected heat pump model."""
    return {
        name: dict(enumerate(definition))
        for name, definition in _REGISTERS_BY_MODEL.get(selected_model, {}).items()
    }


# Translation dictionary (unverändert gültig für alle Modelle)
# ['en', 'de']
remko_reg_translation = {
    "absence_mode": ["Absence mode", "Abwesenheitssmodus"],
    "actual_temp": ["Actual temperature", "Ist-Temperatur"],
    "air_temp_mod": ["Air temperature module", "Lufttemperatur Modul"],
    "block_time_remaining": ["Remaining blocking time", "Verbleibende Sperrzeit"],
    "brine_inlet_temp": ["Inlet temp. source", "Eintrittstemp. Quelle"],
    "brine_outlet_temp": ["Outlet temp. source", "Austrittstemp. Quelle"],
    "buff_temp": ["Buffer tank temp.", "Pufferspeicher Temp."],
    "buffer_target_temp": ["Storage tank setpoint", "Speicher Soll-Temp."],
    "circulation_demand": ["Circulation demand", "Anforderung Zirkulation"],
    "circulation_enabled": ["Domestic hot water circulation", "Warmwasser Zirkulation"],
    "circulation_pump": ["Circulation pump status", "Zirkulationspumpe"],
    "circulation_target_temp": ["Circulation target temp.", "Zirk. Soll-Temp."],
    "circulation_temp": ["Circulation temp.", "Zirkulation Temp."],
    "circulation_type": ["Type of circulation", "Zirkulationstyp"],
    "compressor_cutoff": ["Compressor cut-off", "Verdichtersperre"],
    "compressor_frequency": ["Compressor frequency", "Verdichterfrequenz"],
    "compressor_hours": ["Compressor hours", "Verdichterstunden"],
    "compressor_starts": ["compressor starts", "Kompressorstarts"],
    "compressor_status": ["Compressor status", "Kompressorstatus"],
    "condensing_pressure": ["Condensing pressure", "Verflüssigungsdruck"],
    "damped_out_temp": ["Damped outside temp.", "Gedämpfte Außentemp."],
    "dhw_demand": ["Demand for domestic hot water", "WW Anforderung"],
    "dhw_enabled": ["Domestic hot water heating", "Trinkwassererwärmung"],
    "dhw_heating": ["1x DHW heating", "1x WW aufheizen"],
    "dhw_opmode": ["DHW mode", "WW Modus"],
    "dhw_tank_target_temp": ["DHW tank target temp.", "WW Speicher Soll-Temp."],
    "dhw_tank_temp": ["DHW tank actual temp.", "WW Speicher Ist-Temp."],
    "discharge_temp": ["Discharge pipe temp.", "Heißgastemperatur"],
    "el_consumption": ["Electr. power", "Leistung elektrisch"],
    "energy_DHW_heating": ["Energy DHW heating", "Energie Warmwasser"],
    "energy_electric": ["Electr. energy heatpump ", "Elektrische Energie"],
    "energy_environmental": ["Environmental energy", "Umweltenergie"],
    "energy_heating": ["Energy heating", "Energie Heizen"],
    "energy_thermal": ["Therm. energy heatpump ", "Thermische Energie"],
    "error_status": ["Error status", "Fehlerstatus"],
    "errorcode": ["Error code", "Fehlercode"],
    "errorcode_indoor": ["Error code (indoor)", "Fehlercode (innen)"],
    "errorcode_outdoor": ["Error code (outdoor)", "Fehlercode (außen)"],
    "evaporating_pressure": ["Evaporating pressure", "Verdampfungsdruck"],
    "expansion_valve": [
        "Opening perc. expansion valve",
        "Öffnungsgrad Expansionsventil",
    ],
    "fixed_temp_req": ["Fixed value temp.", "Festwert Temp."],
    "hc1_absence": ["HC1 Absence status", "HK1 Abwesenheitsstatus"],
    "hc1_cooling_control_mode": ["HC1 Cooling control mode", "HK1 Kühlkreis-Modus"],
    "hc1_cooling_fixed_temp": ["HC1 · Fixed cooling setpoint", "HK1 · Festwert Kühlen"],
    "hc1_dew_point": ["HC1 Dew point", "HK1 Taupunkt"],
    "hc1_heating_control_mode": ["HC1 Heating control mode", "HK1 Heizkreis-Modus"],
    "hc1_actual_temp": ["HC1 Actual temperature", "HK1 Ist-Temperatur"],
    "hc1_dewpoint": ["HC1 Dewpoint", "HK1 Taupunkt"],
    "hc1_dewpoint_control": ["HC1 Dewpoint control", "HK1 Taupunktüberwachung"],
    "hc1_enabled": ["1st mixed circuit", "gemischter Kreis"],
    "hc1_energy_cooling": ["HC1 Energy cooling", "HK1 Energie Kühlen"],
    "hc1_energy_heating": ["HC1 Energy heating", "HK1 Energie Heizen"],
    "hc1_flow_rate": ["HC1 Flow rate", "HK1 Volumenstrom"],
    "hc1_flow_temp": ["HC1 Flow temp.", "HK1 Vorlauftemp."],
    "hc1_hvac_mode": ["HC1 HVAC mode", "HK1 HVAC-Modus"],
    "hc1_mixer_position": ["HC1 Mixer position", "HK1 Mischer Position"],
    "hc1_mixer_status": ["HC1 Mixer status", "HK1 Mischer Status"],
    "hc1_op_mode": ["HC1 Operation Mode", "HK1 Betriebsmodus"],
    "hc1_power": ["HC1 Current power", "HK1 Aktuelle Leistung"],
    "hc1_pump_demand": ["HC1 Pump demand", "HK1 Pumpenanforderung"],
    "hc1_pump_speed_abs": ["HC1 Pump speed abs.", "HK1 Pumpendrehzahl abs."],
    "hc1_pump_speed_rel": ["HC1 Pump speed rel.", "HK1 Pumpendrehzahl rel."],
    "hc1_return_temp": ["HC1 Return temp.", "HK1 Rücklauftemp."],
    "hc1_room_climate": ["HC1 Room climate", "HK1 Raumklima"],
    "hc1_room_device": ["HC1 Room control", "HK1 Raumgerät"],
    "hc1_room_temperature_influence": [
        "HC1 Room temperature influence",
        "HK1 Raumtemperatureinfluss",
    ],
    "hc1_room_humidity": ["HC1 Actual humidity", "HK1 Raum Luftfeuchte"],
    "hc1_room_target_temp": ["HC1 Target room temp.", "HK1 Raum Soll-Temp."],
    "hc1_room_temp": ["HC1 Actual room temp.", "HK1 Raum Ist-Temp."],
    "hc1_setpoint_adjust": ["HC1 Setpoint Adjustment", "HK1 Sollwertanpassung"],
    "hc1_setpoint_offset": ["HC1 Setpoint Offset", "HK1 Sollwertverschiebung"],
    "hc1_target_temp": ["HC1 Target temperature", "HK1 Soll-Temperatur"],
    "hc1_timeprog_mode": ["HC1 Mode", "HK1 Modus"],
    "heat_gen_status": ["Heat generator status", "Wärmeerzeuger Status"],
    "heat_water_temp_req": ["Heating water temp. req.", "Heizwasser soll"],
    "heatpump": ["Heat pump", "Wärmepumpe"],
    "heating_actual_temp": ["Heating water temp. (actual)", "Heizwasser Ist-Temp."],
    "heating_circ_mode": ["Heating circuit mode", "Heizkreis Modus"],
    "heating_flow_rate": ["Actual flow rate", "Ist-Volumenstrom"],
    "heating_power_limit_reduced": [
        "Capacity limit HTG (reduced)",
        "Leistungsbegr. HZG (reduziert)",
    ],
    "heating_power_limit_normal": ["Capacity limit HTG", "Leistungsbegr. HZG"],
    "hp_flow_temp": ["Flow temp.", "Vorlauftemp."],
    "hp_mode": ["Heat pump mode", "Wärmepumpenmodus"],
    "hp_return_temp": ["Return temp.", "Rücklauftemp."],
    "hp_state": ["Heat pump status", "Wärmepumpe Status"],
    "hp_target_temp": ["Target temperature", "Zieltemperatur"],
    "hygiene_mode": ["Hygiene function", "Hygienefunktion"],
    "hygiene_status": ["hygiene function", "Hygienefunktion"],
    "indoor_units_mode": ["All indoor units", "Geräteübersicht"],
    "io2_pump_speed_relative": [
        "I/O 2 · A43.2 · Pump speed (relative)",
        "I/O 2 · A43.2 · Pumpendrehzahl (relativ)",
    ],
    "io2_pump_speed_absolute": [
        "I/O 2 · A43.2 · Pump speed (absolute)",
        "I/O 2 · A43.2 · Pumpendrehzahl (absolut)",
    ],
    "io2_flow_temp": ["I/O 2 · S13.2 · Flow temperature", "I/O 2 · S13.2 · Vorlauftemperatur"],
    "io2_flow_rate": ["I/O 2 · S24.2 · Actual flow rate", "I/O 2 · S24.2 · Ist-Volumenstrom"],
    "io2_target_flow_rate": ["I/O 2 · Target flow rate", "I/O 2 · Soll-Volumenstrom"],
    "liquid_temp": ["Liquid temp.", "Flüssigkeitstemperatur"],
    "main_mode": ["Room climate mode", "Raumklima Modus"],
    "mixed_temp": ["Mixed temp.", "Gemischte Temperatur"],
    "opmode": ["Operating mode", "Betriebsmodus"],
    "out_temp": ["Outside temp.", "Außentemperatur"],
    "party_mode": ["Party mode", "Partymodus"],
    "pv_dhw_offset": ["PV domestic hot water offset", "PV-Anhebung Warmwasser"],
    "pv_heating_offset": ["PV heating offset", "PV-Anhebung Heizung"],
    "pv_power_use": ["PV electricity in use", "PV-Strom-Nutzung"],
    "power_own_use": ["Power own use", "Leistung Eigenverbrauch"],
    "pump_speed_rel": ["Pump speed rel.", "Pumpendrehz. rel."],
    "pump_speed_sec_rel": ["Pump speed sec. rel.", "Pumpendrehz. sek. rel."],
    "refrigerant": ["Refrigerant", "Kältemittel"],
    "release_signal": ["Release signal", "Freigabesignal"],
    "source_flow_rate": ["Actual flow rate", "Ist-Volumenstrom"],
    "source_inlet_temp": ["Inlet temperature source", "Eintrittstemperatur Quelle"],
    "source_outlet_temp": ["Outlet temperature source", "Austrittstemperatur Quelle"],
    "source_pump": ["Source pump", "Quellenpumpe"],
    "source_pump_speed": ["Source pump speed", "Drehzahl Quellenpumpe"],
    "storage_tank_status": ["Storage energy", "Speicherenergie"],
    "storage_tank_type": ["Storage energy", "Speicherenergie"],
    "suction_temp": ["Suction line temperature", "Sauggastemperatur"],
    "switch_valve": ["Switch valve", "Umschaltventil"],
    "system_separation": ["System separation", "Systemtrennung FBH"],
    "temp_adjust": ["Colder / hotter", "Kälter / Wärmer"],
    "th_consumption": ["Therm. power", "Leistung thermisch"],
    "timemode": ["Timeprogram function", "Funktion Zeitprogramm"],
    "timeprogram_circ": ["Time program circ.", "Zeitprogramm Zirk."],
    "timeprogram_dhw_a": ["Time program DHW A", "Zeitprogramm WW A"],
    "timeprogram_dhw_b": ["Time program DHW B", "Zeitprogramm WW B"],
    "timeprogram_dhw_c": ["Time program DHW C", "Zeitprogramm WW C"],
    "timeprogram_hc_a": ["Time program HC A", "Zeitprogramm HK A"],
    "timeprogram_hc_b": ["Time program HC B", "Zeitprogramm HK B"],
    "timeprogram_hc_c": ["Time program HC C", "Zeitprogramm HK C"],
    "user_profile": ["User profile", "Benutzerprofil"],
    "utility_block_signal": ["Blocking signal", "Sperrsignal"],
    "water_inlet_temp": ["Water inlet temperature", "Wasser Eintrittstemperatur"],
    "water_outlet_temp": ["Water outlet temperature", "Wasser Austrittstemperatur"],
    "water_temp": ["Water temp.", "Warmwasser Temp."],
    "water_temp_req": ["Water temp. req.", "Warmwasser soll"],
    "dhwopmode0": ["Automatic comfort", "Automatik Komfort"],
    "dhwopmode1": ["Automatic eco", "Automatik Eco"],
    "dhwopmode2": ["Solar/PV only", "Nur Solar/PV"],
    "dhwopmode3": ["Off", "Aus"],
    "mode0": ["Unknown", "Unbekannt"],
    "mode1": ["Auto", "Auto"],
    "mode2": ["Heating", "Heizen"],
    "mode3": ["Standby", "Standby"],
    "mode4": ["Cooling", "Kühlen"],
    "opmode0": ["Unknown / Off", "Unbekannt / Aus"],
    "opmode1": ["Forced off", "Störung"],
    "opmode2": ["Defrosting", "Abtauen"],
    "opmode3": ["Load defr. puffer", "Abtaupuffer"],
    "opmode4": ["DHW loading", "WW Puffer"],
    "opmode5": ["Storage energy", "Speicherenergie"],
    "opmode6": ["Heating", "Heizen"],
    "opmode7": ["Cooling", "Kühlen"],
    "opmode8": ["Pool heating", "Pool"],
    "opmode9": ["Idle", "Umwälzung"],
    "opmode10": ["Standby", "Standby"],
    "opmode11": ["Screed drying", "Estrichtrockung"],
    "opmode12": ["Frost protection", "Frostschutz"],
    "opmode13": ["Test mode", "Prüfbetrieb"],
    "opmode14": ["Blocking signal", "Sperrsignal"],
    "opmode15": ["Hygiene function", "Hygienefunktion"],
    "opmode16": ["Silent mode", "Silent Modus"],
    "timemode0": ["Reduction", "Absenkung"],
    "timemode1": ["Deactivation", "Abschaltung"],
    "user_profile0": ["Profile A", "Profil A"],
    "user_profile1": ["Profile B", "Profil B"],
    "user_profile2": ["Profile C", "Profil C"],
}
