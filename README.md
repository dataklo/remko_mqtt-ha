# Home Assistant Remko-MQTT Integration (dataklo)

Fork maintained by dataklo, based on [Altrec/remko_mqtt-ha](https://github.com/Altrec/remko_mqtt-ha).

![python badge](https://img.shields.io/badge/Made%20with-Python-limegreen)
![HassFest tests](https://github.com/dataklo/remko_mqtt-ha/workflows/Validate%20with%20hassfest/badge.svg)
![github contributors](https://img.shields.io/github/contributors/dataklo/remko_mqtt-ha)
![last commit](https://img.shields.io/github/last-commit/dataklo/remko_mqtt-ha)

This integration allows you to control and monitor your Remko heatpump from Home Assistant. 

# Prerequisite
You need a configured MQTT connection to your heatpump. (Directly or via a broker/bridge like Mosquitto). Username and password are needed for the connection.
- The username is "0000000000000000"
- The password can be found in the smt.min.js file from the web interface.
- ![smt.min.js](docs/smt.min.js.png)

Example config for Mosquitto: (add to mosquitto.conf)
```
# Remko
connection remko-bridge
address <ip_adress>:1883

# Maybe edit V04P28 to match the topic of your heatpump
topic V04P28/# both 0

remote_username 0000000000000000
remote_password <your_password>

start_type automatic
cleansession true
bridge_protocol_version mqttv311
```

# Steps to install
The integration can be installed via [HACS](https://hacs.xyz/), or by manually copying the [`remko_mqtt`](https://github.com/dataklo/remko_mqtt-ha/tree/master/custom_components/) directory to Home Assistant's `config/custom_components/` directory.

## Edit time programs

Add `/remko_mqtt/remko_timeprogram_card.js` as a **JavaScript module** under **Settings → Dashboards → Resources**. If the time program card already has a resource, change its URL there. Home Assistant serves the installed module from this address after each update.

Add **Remko time program** to the dashboard and select the schedule sensor. For the WKF 120 Duo, select **HK1 · Zeitprogramm A**, **B**, or **C**. Use one card per schedule. A manual card uses the same entity selected on the REMKO device page.

```yaml
type: custom:remko-timeprogram-card
entity: sensor.remko_warmepumpe_hk1_zeitprogramm_a
```

HK1 edits use 15-minute slots. The card waits for the current schedule before editing and displays a confirmation when REMKO returns the saved program. The `remko_mqtt.update_timeprogram` action can also update specific weekdays of an HK1 program. The other weekdays retain their current slots. An empty `timeslots` list clears the specified day.

Use 15-minute boundaries for heating and DHW time programs. A full day is displayed as `00:00` to `24:00`. The `remko_mqtt.update_timeprogram` action also accepts `00:00` as a midnight stop for existing automations. Use `24:00` only as a stop time.


## Heating and cooling curves for the WKF 120 Duo

With **WKF 120 Duo** selected, Home Assistant creates four number entities for the first mixed circuit. Each curve has a flow temperature at +20 °C outdoors and a flow temperature at its design outdoor temperature. The values come from the heat pump and an edit is confirmed when the device reports the new curve.

Add `/remko_mqtt/remko_curve_card.js` as a **JavaScript module** under **Settings → Dashboards → Resources**. If you already use the curve card, edit its resource URL there once. HACS installs the matching chart module with each integration update. Reload the dashboard after restarting Home Assistant to load the updated module.

For a new card, add a manual card and replace the example IDs with the four curve entities from your REMKO device.

```yaml
type: custom:remko-curve-card
heating_start: number.your_heating_curve_start
heating_end: number.your_heating_curve_end
cooling_start: number.your_cooling_curve_start
cooling_end: number.your_cooling_curve_end
```

The card shows outdoor temperatures from +20 to −20 °C for heating and +20 to +65 °C for cooling. Each design point remains at the outdoor temperature configured on the unit.

The pink marker uses the measured outdoor temperature and current HK1 flow target. The card displays how far the controller target is above or below the curve at the same outdoor temperature. In fixed mode it compares with the fixed setpoint.

Add the optional keys below to override those readings, show the red actual temperature marker or edit circuit modes and fixed setpoints. Replace the examples with your REMKO entity IDs.

```yaml
outdoor_temperature: sensor.your_outdoor_temperature
flow_target: sensor.your_hk1_target_temperature
flow_actual: sensor.your_hk1_actual_temperature
heating_mode: select.your_hk1_heating_control_mode
cooling_mode: select.your_hk1_cooling_control_mode
heating_fixed: number.your_hk1_fixed_heating_setpoint
cooling_fixed: number.your_hk1_fixed_cooling_setpoint
```

Enable `HK1 Ist-Temperatur` on the REMKO device page to show the red actual temperature marker. Enable the previously installed heating fixed setpoint there if the entity is disabled and you want to adjust it from the card.

## Compressor cycle runtime

The WKF 120 Duo has a runtime sensor in minutes for each compressor. It starts at the compressor's next observed start and holds the last duration after it stops. Add both entities to a dashboard or a history graph to compare the two units. Use the existing defrost status to identify defrost periods.

The sensors resume a running cycle after a Home Assistant restart if the compressor status and start counter confirm the same cycle. The `estimated` attribute is set when the start was first received mid-cycle or when only part of the duration was observed. After a loss of MQTT data, the sensors wait for fresh readings.

## PV status, dew point and rolling performance

On the WKF 120 Duo, the **PV electricity in use** binary sensor shows when REMKO is using PV power. The two PV offsets show the continuous heating and hot water setpoint increases in kelvin. The HK1 dew point is available as a temperature sensor.

The **60-, 120- and 180-minute** performance sensors divide heat delivered by electrical energy consumed within the respective recent window. The 180-minute window matches the three-hour thermal-power average. The REMKO counters report whole kWh, so longer windows usually vary less at low load. Each sensor needs a full window of valid paired measurements. The integration can fill this window from Home Assistant's Recorder when the source sensors were recorded. You can show all three in a standard **History Graph** dashboard card.

```yaml
type: history-graph
title: Wärmepumpe · Arbeitszahl
hours_to_show: 24
entities:
  - sensor.your_performance_60_min
  - sensor.your_performance_120_min
  - sensor.your_performance_180_min
```

### External power meter for the performance factor

Open **Settings → Devices & services → Remko MQTT → Configure** (**Einstellungen → Geräte & Dienste → Remko MQTT → Konfigurieren**). In **External electrical power sensor for performance factor** (**Externer Stromleistungssensor für Arbeitszahl**), select your meter's live power entity in **W** or **kW** and save. For example, select the Victron entity `sensor.heizung_leistung`. An enabled entity with that ID is picked up by default. Select your own entity if it has a different ID. Clear the selection and save to use the REMKO energy counters.

With an external meter selected, the existing **Arbeitszahl (60/120/180 min)** entities integrate REMKO thermal power and the selected electrical power over the same time window. Use a meter that covers the electrical loads you want included, such as the heat pumps, circulation pumps and electric heater. For the Recorder history to be available, enable the REMKO instantaneous thermal-power sensor and record it along with the selected electrical-power sensor. In REMKO counter mode, record the electrical and thermal energy counters.

## Three-hour average thermal power

For the WKF 120 Duo, the **Thermal power (3 h average)** sensor reports the time-weighted average of REMKO thermal power in watts. It includes intervals with a reported value of 0 W, such as a compressor stop. After a restart, the integration uses the last three hours of recorded thermal-power readings and continues with live MQTT. A complete window is required. An unavailable source or Recorder gap longer than five minutes limits the history used. Add it to a dashboard tile or a history graph to follow how average heat output changes.

## Additional WKF 120 Duo readings

The Duo register catalogue includes HK1 settings and editable schedules, I/O and outdoor-unit diagnostics, native REMKO performance and averaged-power readings, and additional energy and status data. The HK1 A/B/C schedules are separate from the existing unmixed-circuit schedules. The sensor attributes include the REMKO register number (`remko_code`) and, where applicable, the decoded schedule or active message codes.

The main readings are enabled by default. To request an optional reading, open **Settings → Devices & services → Entities**, filter for Remko MQTT and disabled entities, and enable the desired sensor. Values depend on the registers the controller returns. For example, an S15.2 return probe reporting the 300 °C placeholder appears as unavailable. REMKO's native COP is displayed separately from the rolling performance factors.

# Configuration
This integration can be configured through the Home Assistant UI. From the Devices & Services page click 'Add Integration' and search for 'Remko MQTT Integration (dataklo)'. Select **WKF 120 Duo** for that model. It uses the WKF register map.

_The heatpump sends a message every second. To reduce log entries you can skip messages with the 'Skipped MQTT messages' config option._

## Debugging
Make sure you see proper mqtt messages from the heatpump in a MQTT-Explorer before setting up HA.

Debug messages are not yet fully implemented.

# Available data
The data available is listed in [REGISTERS.md](https://github.com/dataklo/remko_mqtt-ha/blob/master/REGISTERS.md)

# Features and Limitations
- Currently, provides all data from the heatpump in the form of sensors and binary sensors
- Allows control over the heatpump
- Only works with software versions 4.26+ (earlier version are not yet tested)

# Contributing
Contributions are welcome! If you'd like to contribute, feel free to pick up anything on the current [GitHub issues](https://github.com/dataklo/remko_mqtt-ha/issues) list!
The naming, translation and grouping of registers can be improved, your input is appreciated. Most of it is in the [remko_regs.py](https://github.com/dataklo/remko_mqtt-ha/blob/master/custom_components/remko_mqtt/remko_regs.py)

All help improving the integration is appreciated!









