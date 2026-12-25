---
manufacturer: Linptech
name: Temperature Humidity Sensor KS2
model: KS2BB
image: Linptech_KS2BB.png
physical_description:
broadcasted_properties:
  - temperature
  - humidity
  - one btn switch
  - battery
  - rssi
broadcasted_property_notes:
  - property: one btn switch
    note: returns 'single press', 'double press' or 'long press'
broadcast_rate:
active_scan:
encryption_key: true
custom_firmware:
notes:
  - The switch sensor state will return to `no press` after the time set with the [reset_timer](configuration_params#reset_timer) option. It is advised to change the reset time to 1 second (default = 35 seconds).
---
