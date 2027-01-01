---
manufacturer: Beckett Corp.
name: Genisys oil burner interface
model: BeckettLink 7652a
image: Beckett_BeckettLinkPro-7652a_Genisys-7505.jpg
physical_description: Rectangular box which plugs in to a Beckett HVAC control module .
broadcasted_properties:
  - rssi
  - burner_state
  - burner_last_end_cause
  - burner_cycle_count
  - burner_product
  - burner_device
  - burner_serial
  - burner_is_bootloader
  - burner_connectable
  - burner_advertisement_version

broadcasted_property_notes:
  - property: burner_state
    note: >
      indicates the current operational state of the burner. Reported for `Genisys75xx` (oil), `GenisysGas` and `Genisys7505` only. Besides the values below, it is `Bootloader` in bootloader mode and `Unknown` for an unrecognised value.

      `Genisys75xx`:

        * `Reset`
        * `Standby`
        * `TransitionToTFI`
        * `RelayTest`
        * `Prepurge`
        * `TFI`
        * `CarryOver`
        * `Run`
        * `PostPurge`
        * `PumpPrime`
        * `Recycle`
        * `Lockout`

      `GenisysGas`:

        * `Reset`
        * `Standby`
        * `TransitionToTFI`
        * `RelayTest`
        * `Prepurge`
        * `TFI`
        * `FlameValidation`
        * `Run`
        * `PostPurge`
        * `Interpurge`
        * `Lockout`

      `Genisys7505`:

        * `Standby`
        * `MotorRelayTest`
        * `Prepurge`
        * `TFI`
        * `CarryOver`
        * `Run`
        * `PostPurge`
        * `Recycle`
        * `Lockout`
        * `PumpPrime`
        * `MotorRelayFeedbackTest`
        * `NoIgnitionPrePurge`
  - property: burner_last_end_cause
    note: >
      reason the last cycle ended, for the same products as `burner_state`. It is also `Bootloader` in bootloader mode and `Unknown` for an unrecognised value.

      `Genisys75xx` and `GenisysGas`:

        * `Running`
        * `ManualShutdown`
        * `TTOpen`
        * `LimitOpen`
        * `PumpPrime`
        * `PowerLoss`
        * `InternalError`
        * `DidNotLight`
        * `FlameEndOfPretime`
        * `FlameInStandby`
        * `BVInStandby`
        * `CAPInStandby`
        * `LowVoltage`
        * `LowVoltageLog`
        * `RelayFailureStage1`
        * `CAPStuckOpen`
        * `CAPOpen`
        * `BVOpen`
        * `FlameInPostPurge`
        * `FlameLoss`
        * `RelayFailureStage2`
        * `RelayFailureStage3`
        * `FlameShortedMeas`
        * `FlameInInterpurge`
        * `InlinePswOpen`
        * `FlameSenseError`
        * `FlameCurrentOverRange`

      `Genisys7505`:

        * `NoEndCauseReported`
        * `CFHEnded`
        * `FlameLoss`
        * `PumpPrime`
        * `ManualShutdown`
        * `LowVoltage`
        * `DidNotLight`
        * `FlameEndOfPretime`
        * `RelayFailure`
  - property: burner_cycle_count
    note: >
      indicates how many times the burner has ignited. `It persists through power loss.
  - property: burner_product
    note: >
      can have the following values:
        * `Genisys75xx`
        * `Iot7653`
        * `Genisys7505`
        * `Iot7652`
        * `GenisysGas`
        * `Ofc`
        * `OfcComms`
        * `GenisysDcOil`
        * `GenisysDcComms`
        * `Aquasmart`
        * `AquasmartComms`
  - property: burner_device
    note: >
      identifies the hardware model of the burner within its `burner_product` family. Not reported when no name is known.

        * `Genisys_7565`, `Genisys_7585` (`Genisys75xx`)
        * `Genisys_7595` (`GenisysGas`)
        * `Ofc_7597` (`Ofc`)
        * `Genisys_7505_7575`, `Genisys_7556`, `Genisys_7559`, `Genisys_7580` (`Genisys7505`)
        * `Iot_7653` (`Iot7653`)
        * `BeckettLinkPro_7652` (`Iot7652`)
  - property: burner_serial
    note: >
      belongs to the burner control module.
  - property: burner_is_bootloader
    note: >
      indicates whether the burner is currently running in bootloader/firmware-update mode (as the device supports OTA DFU)
  - property: burner_connectable
    note: >
      specifies whether the burner is advertising itself as connectable over BLE.
broadcast_rate:
active_scan: true
encryption_key:
custom_firmware:
notes:
  - Active scan is not required. It *might* give higher resolution data, allowing closer tracking of burner ignition cycles. Battery life is irrelevant since the system is mains powered.
  - The device is a BLE interface module to a modular HVAC burner system. The exact nomenclature is fuzzy. It was tested on a `BeckettLink Pro 7652a` BLE interface, coupled to a `Genisys 7505` burner control.
  - In principle this integration supports all Beckett systems which compatible with the `BeckettLink Pro 7652a` BLE interface. However, only the `Genisys 7505` burner control host module has been tested. In other words `burner_product` describes the burner control, not the BLE module which sends the advertisement, e.g. a 7505 burner control behind a BeckettLinkPro is reported as `Genisys7505`.
  - These `7652a` modules are expensive on EBay, but cheap -- With overnight shipping -- From arbitrary online parts houses. The `7652a` is discontinued. However, its protocol may be substantially or entirely similar to other Beckett BLE interfaces.
  - This integration was developed by inspecting a React Native bundle inside the `MyTechnician` android app.
  - The wire protocol between the `7652a` BLE interface and the `7505` (or any other) burner control module is plain old RS232, with a very similar structure to the un-XORed BLE ADV packet.
  - Much more interesting and complete diagnostic data is available via actively read characteristics *(i.e. outside the scope of this passive BLE integration)*, but, required to read these characteristics is a physical presence check comprising a press of the "reset" button on the burner control module. It is currently unknown whether this can be overridden on stock firmware. Also, exposing the burner control's writeable characteristics -- Config *and firmware update* -- presents additional risk.
---
