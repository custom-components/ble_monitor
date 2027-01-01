---
manufacturer: Victron Energy
name: Battery Monitor
model: SmartShunt and BMV
image:
physical_description:
broadcasted_properties:
  - voltage
  - current
  - battery
  - rssi
broadcasted_property_notes:
  - property: battery
    note: the state of charge
broadcast_rate:
active_scan:
encryption_key: true
custom_firmware:
notes:
  - Enable `Instant readout via Bluetooth` in the product info of the device in the VictronConnect app. The encryption key is the `Advertisement Key` that is shown there.
---
