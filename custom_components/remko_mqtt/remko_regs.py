"""Remko MQTT registries."""

# Model definitions
WKF = "wkf"
WKF_120_DUO = "wkf_120_duo"
WSP = "wsp"
WKF_MODELS = {WKF, WKF_120_DUO}
ALL = WKF_MODELS | {WSP}

# Remko generated register definitions
FIELD_REGID = 0
FIELD_REGTYPE = 1
FIELD_UNIT = 2
FIELD_MINVALUE = 3
FIELD_MAXVALUE = 4
FIELD_FACTOR = 5
FIELD_ACTIVE = 6

# Registers definition list
# Format: (Entity_Key, [Register_ID, Type, Unit, Min, Max, Factor, Active], Supported_Models)
REMKO_REGISTERS = [
    ("heatpump", ["1003", "sensor_mode", "", "", "", "", False], ALL),
    ("dhw_opmode", ["1079", "select_input", "", 0, 16, "", True], ALL),
    ("timeprogram_dhw_a", ["1081", "timeprogram", "", "", "", "", False], ALL),
    ("water_temp_req", ["1082", "sensor_temp_inp", "ºC", 20.0, 60.0, "", True], ALL),
    ("hc1_heating_curve", ["1146", "curve", "", "", "", "", True], {WKF_120_DUO}),
    ("hc1_heating_curve_reference", ["1250", "curve_reference", "", "", "", "", True], {WKF_120_DUO}),
    ("hc1_cooling_curve_reference", ["1388", "curve_reference", "", "", "", "", True], {WKF_120_DUO}),
    ("hc1_cooling_curve", ["2271", "curve", "", "", "", "", True], {WKF_120_DUO}),
    ("circulation_type", ["1085", "sensor_mode", "", "", "", "", False], ALL),
    ("main_mode", ["1088", "select_input", "", "", "", "", True], {WSP}),
    ("dhw_enabled", ["1137", "sensor_mode", "", "", "", "", False], ALL),
    ("hygiene_mode", ["1144", "sensor_mode", "", "", "", "", False], ALL),
    ("hc1_enabled", ["1145", "sensor_mode", "", "", "", "", False], ALL),
    ("buffer_target_temp", ["1220", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("indoor_units_mode", ["1249", "sensor_mode", "", "", "", "", False], ALL),
    ("hc1_dewpoint_control", ["1271", "sensor_mode", "", "", "", "", False], ALL),
    ("circulation_enabled", ["1274", "sensor_mode", "", "", "", "", False], ALL),
    ("hc1_room_device", ["1285", "sensor_mode", "", "", "", "", False], ALL),
    ("timeprogram_circ", ["1555", "timeprogram", "", "", "", "", False], ALL),
    ("storage_tank_type", ["1561", "sensor_mode", "", "", "", "", False], ALL),
    (
        "heating_power_limit_reduced",
        ["1566", "sensor_percent_inp", "%", 30, 100, "", False],
        ALL,
    ),
    (
        "heating_power_limit_normal",
        ["1576", "sensor_percent_inp", "%", 30, 100, "", False],
        ALL,
    ),
    ("timeprogram_hc_a", ["1785", "timeprogram", "", "", "", "", False], ALL),
    ("absence_mode", ["1893", "switch", "", "", "", "", True], ALL),
    ("party_mode", ["1894", "switch", "", "", "", "", True], ALL),
    ("user_profile", ["1936", "select_input", "", "", "", "", True], ALL),
    ("timeprogram_dhw_b", ["1939", "timeprogram", "", "", "", "", False], ALL),
    ("timeprogram_dhw_c", ["1940", "timeprogram", "", "", "", "", False], ALL),
    ("timeprogram_hc_b", ["1941", "timeprogram", "", "", "", "", False], ALL),
    ("timeprogram_hc_c", ["1942", "timeprogram", "", "", "", "", False], ALL),
    ("temp_adjust", ["1946", "sensor_temp_inp", "ºC", -10.0, 10.0, "", True], ALL),
    ("main_mode", ["1951", "select_input", "", "", "", "", True], WKF_MODELS),
    ("system_separation", ["1967", "sensor_mode", "", "", "", "", False], ALL),
    ("heating_circ_mode", ["1972", "switch", "", "", "", "", False], ALL),
    (
        "hc1_heating_control_mode",
        ["1973", "select_input", "", 0, 1, "", True],
        {WKF_120_DUO},
    ),
    (
        "fixed_temp_req",
        ["1974", "sensor_temp_inp", "ºC", 20.0, 60.0, "", False],
        ALL - {WKF_120_DUO},
    ),
    (
        "fixed_temp_req",
        ["1974", "sensor_fixed_temp_inp", "ºC", 10.0, 60.0, "", True],
        {WKF_120_DUO},
    ),
    (
        "hc1_cooling_control_mode",
        ["2265", "select_input", "", 0, 1, "", True],
        {WKF_120_DUO},
    ),
    (
        "hc1_cooling_fixed_temp",
        ["2268", "sensor_fixed_temp_inp", "ºC", 10.0, 35.0, "", True],
        {WKF_120_DUO},
    ),
    ("timemode", ["2149", "select_input", "", "", "", "", True], ALL),
    ("opmode", ["5001", "sensor_mode", "", "", "", "", True], ALL),
    ("error_status", ["5002", "binary_sensor", "", "", "", "", False], ALL),
    ("hp_target_temp", ["5003", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("release_signal", ["5004", "binary_sensor", "", "", "", "", False], ALL),
    ("compressor_cutoff", ["5005", "binary_sensor", "", "", "", "", False], ALL),
    ("hp_mode", ["5006", "sensor_mode", "", "", "", "", False], ALL),
    ("circulation_temp", ["5027", "sensor_temp", "ºC", "", "", "", True], ALL),
    ("out_temp", ["5032", "sensor_temp", "ºC", "", "", "", True], ALL),
    ("actual_temp", ["5034", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("hc1_target_temp", ["5035", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("hc1_actual_temp", ["5036", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("dhw_tank_target_temp", ["5038", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("water_temp", ["5039", "sensor_temp", "ºC", "", "", "", True], ALL),
    ("circulation_target_temp", ["5041", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("hc1_pump_speed_abs", ["5044", "sensor_num", "rpm", "", "", "", False], ALL),
    ("hc1_room_temp", ["5048", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("hp_state", ["5049", "sensor_mode", "", "", "", "", False], ALL),
    ("heat_gen_status", ["5051", "binary_sensor", "", "", "", "", True], ALL),
    ("mixed_temp", ["5055", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("damped_out_temp", ["5056", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("hc1_flow_rate", ["5059", "sensor_num", "l/min", "", "", "", False], ALL),
    ("dhw_demand", ["5064", "sensor_mode", "", "", "", "", False], ALL),
    ("hc1_room_humidity", ["5067", "sensor_num", "%rH", "", "", "", False], ALL),
    ("hc1_op_mode", ["5068", "sensor_mode", "", "", "", "", False], ALL),
    ("hc1_power", ["5071", "sensor_num", "kW", "", "", "", False], ALL),
    ("source_outlet_temp", ["5076", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("hc1_room_target_temp", ["5077", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("errorcode_outdoor", ["5078", "sensor_mode", "", "", "", "", False], ALL),
    (
        "heat_water_temp_req",
        ["5085", "sensor_temp_inp", "ºC", 20.0, 60.0, "", True],
        ALL,
    ),
    ("hc1_energy_heating", ["5089", "sensor_en", "kWh", "", "", "", False], ALL),
    ("hc1_energy_cooling", ["5093", "sensor_en", "kWh", "", "", "", False], ALL),
    ("energy_electric", ["5105", "sensor_en", "kWh", "", "", "", True], ALL),
    ("source_inlet_temp", ["5107", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("source_pump_speed", ["5113", "sensor_num", "%", "", "", "", False], ALL),
    ("energy_thermal", ["5119", "sensor_en", "kWh", "", "", "", False], ALL),
    ("hc1_return_temp", ["5123", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("hc1_flow_temp", ["5124", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("storage_tank_status", ["5130", "sensor_mode", "", "", "", "", False], ALL),
    ("buff_temp", ["5131", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("hp_flow_temp", ["5132", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("circulation_demand", ["5133", "sensor_mode", "", "", "", "", False], ALL),
    ("liquid_temp", ["5139", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("air_temp_mod", ["5145", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("discharge_temp", ["5146", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("hc1_room_climate", ["5148", "sensor_mode", "", "", "", "", False], ALL),
    ("circulation_pump", ["5151", "binary_sensor", "", "", "", "", False], ALL),
    ("hc1_mixer_status", ["5156", "sensor_mode", "", "", "", "", False], ALL),
    ("hc1_mixer_position", ["5157", "sensor_num", "%", "", "", "", False], ALL),
    ("brine_inlet_temp", ["5158", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("switch_valve", ["5162", "binary_sensor", "", "", "", "", False], ALL),
    ("utility_block_signal", ["5174", "sensor_mode", "", "", "", "", False], ALL),
    ("heating_actual_temp", ["5190", "sensor_temp", "ºC", "", "", "", True], ALL),
    ("errorcode_indoor", ["5204", "sensor_mode", "", "", "", "", False], ALL),
    ("compressor_frequency", ["5205", "sensor_freq", "Hz", "", "", "", False], ALL),
    ("power_own_use", ["5231", "sensor_el", "W", "", "", "", False], ALL),
    (
        "io2_pump_speed_relative",
        ["5263", "sensor_num", "%", "", "", 1, True],
        {WKF_120_DUO},
    ),
    (
        "io2_pump_speed_absolute",
        ["5268", "sensor_num", "rpm", "", "", 1, True],
        {WKF_120_DUO},
    ),
    ("el_consumption", ["5320", "sensor_el", "W", "", "", "", True], ALL),
    ("th_consumption", ["5321", "sensor_el", "W", "", "", "", False], ALL),
    ("energy_heating", ["5374", "sensor_en", "kWh", "", "", "", True], ALL),
    ("energy_DHW_heating", ["5376", "sensor_en", "kWh", "", "", "", True], ALL),
    ("brine_outlet_temp", ["5466", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("hc1_setpoint_adjust", ["5520", "sensor_temp", "K", "", "", "", False], ALL),
    ("hc1_absence", ["5525", "sensor_mode", "", "", "", "", False], ALL),
    ("source_flow_rate", ["5529", "sensor_num", "l/min", "", "", "", False], ALL),
    ("hc1_timeprog_mode", ["5551", "sensor_mode", "", "", "", "", False], ALL),
    ("block_time_remaining", ["5572", "sensor_num", "min", "", "", "", False], ALL),
    ("pump_speed_rel", ["5575", "sensor_num", "%", "", "", "", False], ALL),
    ("hc1_pump_speed_rel", ["5577", "sensor_num", "%", "", "", "", False], ALL),
    ("pump_speed_sec_rel", ["5578", "sensor_num", "%", "", "", "", False], ALL),
    ("hp_return_temp", ["5581", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("heating_flow_rate", ["5582", "sensor_num", "l/min", "", "", 0.1, False], ALL),
    (
        "hc1_dew_point",
        ["5591", "sensor_temp", "ºC", "", "", "", True],
        {WKF_120_DUO},
    ),
    ("energy_environmental", ["5600", "sensor_en", "kWh", "", "", "", False], ALL),
    ("pv_power_use", ["5602", "binary_sensor", "", "", "", "", True], {WKF_120_DUO}),
    (
        "pv_dhw_offset",
        ["5603", "sensor_num_signed", "K", "", "", 0.1, True],
        {WKF_120_DUO},
    ),
    (
        "pv_heating_offset",
        ["5604", "sensor_num_signed", "K", "", "", 0.1, True],
        {WKF_120_DUO},
    ),
    ("water_inlet_temp", ["5609", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("water_outlet_temp", ["5610", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("suction_temp", ["5612", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("evaporating_pressure", ["5613", "sensor_num", "bar", "", "", "", False], ALL),
    ("condensing_pressure", ["5614", "sensor_num", "bar", "", "", "", False], ALL),
    ("expansion_valve", ["5615", "sensor_num", "%", "", "", "", False], ALL),
    ("compressor_status", ["5625", "binary_sensor", "", "", "", "", False], ALL),
    ("dhw_heating", ["5693", "action", "", "", "", "", True], ALL),
    ("hc1_hvac_mode", ["5711", "sensor_mode", "", "", "", "", False], ALL),
    ("hc1_setpoint_offset", ["5718", "sensor_temp", "ºC", "", "", "", False], ALL),
    ("source_pump", ["5722", "binary_sensor", "", "", "", "", False], ALL),
    (
        "io2_flow_temp",
        ["5736", "sensor_temp", "ºC", "", "", "", True],
        {WKF_120_DUO},
    ),
    (
        "io2_flow_rate",
        ["5739", "sensor_num", "l/min", "", "", 0.1, True],
        {WKF_120_DUO},
    ),
    ("hc1_pump_demand", ["5799", "binary_sensor", "", "", "", "", False], ALL),
    ("hygiene_status", ["5803", "sensor_mode", "", "", "", "", False], ALL),
    ("compressor_starts", ["5822", "sensor_counter", "", 0, 65535, "", False], ALL),
    ("compressor_hours", ["5824", "sensor_counter", "h", 0, "", "", False], ALL),
    (
        "io2_target_flow_rate",
        ["5860", "sensor_num", "l/min", "", "", 0.1, True],
        {WKF_120_DUO},
    ),
    ("refrigerant", ["5891", "sensor_mode", "", "", "", "", False], ALL),
    ("errorcode", ["5892", "sensor_mode", "", "", "", "", False], ALL),
]


def get_remko_regs(selected_model: str = WKF) -> dict:
    """Return register map for the selected heat pump model."""
    regs = {}
    for key, reg_data, supported_models in REMKO_REGISTERS:
        if selected_model in supported_models:
            if isinstance(reg_data, list):
                reg_dict = dict(enumerate(reg_data))
            else:
                reg_dict = reg_data
            regs[key] = reg_dict
    return regs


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


# Display names for the first I/O on installations with two I/O modules.
WKF_120_DUO_SENSOR_NAMES = {
    "pump_speed_rel": [
        "I/O 1 · A43 · Pump speed (relative)",
        "I/O 1 · A43 · Pumpendrehzahl (relativ)",
    ],
    "hp_flow_temp": ["I/O 1 · S13 · Flow temperature", "I/O 1 · S13 · Vorlauftemperatur"],
    "hp_return_temp": ["I/O 1 · S15 · Return temperature", "I/O 1 · S15 · Rücklauftemperatur"],
    "heating_flow_rate": ["I/O 1 · S24 · Actual flow rate", "I/O 1 · S24 · Ist-Volumenstrom"],
}

# Register pairs shown on the WKF 120 Duo's WP 1 and WP 2 diagnostic pages.
# Each row contains the name, two register IDs, type, unit, scaling and labels.
_DUO_DIAGNOSTICS = (
    ("state", "5049", "5734", "sensor_mode", "", 1, "Heat pump status", "Wärmepumpenstatus"),
    (
        "block_time", "5572", "5735", "sensor_num", "min", 1,
        "Remaining lockout", "Verbleibende Sperrzeit",
    ),
    ("defrost", "5626", "5247", "binary_sensor", "", 1, "Defrost status", "Abtaustatus"),
    (
        "compressor_status", "5625", "5165", "binary_sensor", "", 1,
        "Compressor status", "Kompressorstatus",
    ),
    ("error_status", "5002", "5177", "binary_sensor", "", 1, "Error status", "Fehlerstatus"),
    (
        "errorcode_outdoor", "5078", "5209", "sensor_mode", "", 1,
        "Outdoor error code", "Fehlercode (außen)",
    ),
    (
        "errorcode_indoor", "5204", "5210", "sensor_mode", "", 1,
        "Indoor error code", "Fehlercode (innen)",
    ),
    (
        "target_temp", "5003", "5567", "sensor_temp", "ºC", 0.1,
        "Target temperature", "Zieltemperatur",
    ),
    ("release", "5004", "5732", "binary_sensor", "", 1, "Release signal", "Freigabesignal"),
    (
        "compressor_cutoff", "5005", "5731", "binary_sensor", "", 1,
        "Compressor lockout", "Verdichtersperre",
    ),
    ("mode", "5006", "5733", "sensor_mode", "", 1, "Heat pump mode", "Wärmepumpenmodus"),
    (
        "max_frequency", "5180", "5226", "sensor_num", "%", 1,
        "Maximum frequency", "Maximale Frequenz",
    ),
    (
        "compressor_frequency", "5205", "5238", "sensor_freq", "Hz", 1,
        "Compressor frequency", "Verdichterfrequenz",
    ),
    ("fan_status", "5135", "5201", "binary_sensor", "", 1, "Fan status", "Lüfterstatus"),
    ("fan_speed", "5743", "5744", "sensor_num", "rpm", 1, "Fan speed", "Lüfterdrehzahl"),
    (
        "air_temp", "5145", "5206", "sensor_temp", "ºC", 0.1,
        "Outdoor unit air temperature", "Lufttemperatur AM",
    ),
    (
        "liquid_temp", "5139", "5142", "sensor_temp", "ºC", 0.1,
        "Refrigerant temperature", "Kältemitteltemperatur",
    ),
    (
        "coil_temp", "5200", "5189", "sensor_temp", "ºC", 0.1,
        "Coil temperature", "Registertemperatur",
    ),
    (
        "discharge_temp", "5146", "5188", "sensor_temp", "ºC", 0.1,
        "Discharge temperature", "Heißgastemperatur",
    ),
    (
        "reversing_valve", "5136", "5202", "binary_sensor", "", 1,
        "Four-way valve", "Vier-Wege-Ventil",
    ),
    ("test_mode", "5126", "5028", "binary_sensor", "", 1, "Outdoor unit test mode", "Testmodus AM"),
    ("current", "5138", "5235", "sensor_num", "A", 0.1, "Current draw", "Stromaufnahme"),
    (
        "expansion_valve_position", "5745", "5746", "sensor_num", "", 1,
        "Expansion valve position", "Position Expansionsventil",
    ),
    (
        "expansion_valve", "5615", "5101", "sensor_num", "%", 1,
        "Expansion valve opening", "Öffnungsgrad Expansionsventil",
    ),
    (
        "compressor_starts", "5822", "5825", "sensor_counter", "", 1,
        "Compressor starts", "Kompressorstarts",
    ),
    (
        "runtime_minutes", "5823", "5828", "sensor_num", "min", 1,
        "Runtime (minutes)", "Laufzeit (Minuten)",
    ),
    (
        "compressor_hours", "5824", "5843", "sensor_counter", "h", 1,
        "Runtime (hours)", "Laufzeit (Stunden)",
    ),
)

# Keep the keys of existing entities so they retain their registry identities.
_duo_existing_names = {
    data[FIELD_REGID]: name
    for name, data, models in REMKO_REGISTERS
    if WKF_120_DUO in models
}
for key, wp1, wp2, reg_type, unit, factor, english, german in _DUO_DIAGNOSTICS:
    for pump, reg_id in enumerate((wp1, wp2), start=1):
        name = _duo_existing_names.get(reg_id)
        if name is None:
            name = f"wp{pump}_{key}"
            REMKO_REGISTERS.append(
                (name, [reg_id, reg_type, unit, "", "", factor, True], {WKF_120_DUO})
            )
        WKF_120_DUO_SENSOR_NAMES[name] = [
            f"WP {pump} · {english}",
            f"WP {pump} · {german}",
        ]

REMKO_REGISTERS.append(
    ("wp_max_flow_temp", ["5061", "sensor_temp", "ºC", "", "", "", True], {WKF_120_DUO})
)
WKF_120_DUO_SENSOR_NAMES["wp_max_flow_temp"] = [
    "WP 1/2 · Maximum flow temperature",
    "WP 1/2 · Maximale Vorlauftemperatur",
]
WKF_120_DUO_SENSOR_NAMES["liquid_temp"][0] += " S07"
WKF_120_DUO_SENSOR_NAMES["liquid_temp"][1] += " S07"
WKF_120_DUO_SENSOR_NAMES["wp2_liquid_temp"][0] += " S07.2"
WKF_120_DUO_SENSOR_NAMES["wp2_liquid_temp"][1] += " S07.2"

_DUO_STATUS_TEXT = {
    0: ("Ready", "Bereit"),
    1: ("Start delay", "Vorlaufzeit"),
    2: ("Blocked", "Gesperrt"),
    3: ("Lockout delay", "Sperrzeit"),
    4: ("Locked", "Verriegelt"),
    5: ("Disabled", "Deaktiviert"),
}
_DUO_MODE_TEXT = {0: ("Cooling", "Kühlen"), 1: ("Heating", "Heizen")}

# Error codes on these pages are displayed as numbers.
WKF_120_DUO_MODE_VALUES = {
    "5049": _DUO_STATUS_TEXT,
    "5734": _DUO_STATUS_TEXT,
    "5006": _DUO_MODE_TEXT,
    "5733": _DUO_MODE_TEXT,
    "5078": {},
    "5204": {},
    "5209": {},
    "5210": {},
}
