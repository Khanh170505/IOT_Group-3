# D4 — Reference Wiring & Hardware Architecture (ESP32-C3 + ENS160/AHT21)

> **Scope note:** This project is delivered as a **simulator-only** implementation (Wokwi ESP32-C3). No physical assembly or sensor calibration was required for grading. This document serves as the reference wiring specification aligned with `D2_BILL_OF_MATERIALS.md` for future physical prototyping.

## 1. Components

| Component | Role | Operating Voltage | Interface |
| :--- | :--- | :--- | :--- |
| **ESP32-C3 DevKit** | Microcontroller (Wi-Fi, MQTT/TLS client) | 3.3 V logic (5 V USB input) | I2C master |
| **ENS160** | Multi-gas sensor (eCO2, TVOC, AQI) | 3.3 V | I2C (`0x53` default) |
| **AHT21** | Temperature & Relative Humidity sensor | 3.3 V | I2C (`0x38` default) |
| **USB-C Power Supply** | Regulated 5 V power source | 5 V DC (≥ 1 A) | USB-C |

## 2. Wiring Table (I2C Bus)

| ESP32-C3 Pin | ENS160 + AHT21 Breakout Pin | Function | Notes |
| :--- | :--- | :--- | :--- |
| `3V3` | `VIN` / `VCC` | Power (3.3 V) | **Do not connect to 5 V** if the breakout has no 3.3 V regulator |
| `GND` | `GND` | Common Ground | Shared ground reference |
| `GPIO 8` | `SDA` | I2C Data | Default SDA on ESP32-C3 (configurable in firmware) |
| `GPIO 9` | `SCL` | I2C Clock | Default SCL on ESP32-C3 (configurable in firmware) |

> **Pull-up resistors & logic levels:** Both the ESP32-C3 and the ENS160/AHT21 breakout operate natively at **3.3 V logic**, so no level shifter is required. Standard I2C breakout modules already include 4.7 kΩ–10 kΩ pull-up resistors on `SDA` and `SCL` to `3.3 V`.

## 3. Schematic Diagram (ASCII)

```text
+-------------------+                +------------------------+
|   ESP32-C3        |                |   ENS160 + AHT21       |
|   DevKit          |                |   I2C Combo Breakout   |
|                   |                |                        |
|              3V3  +----------------+  VCC / VIN (3.3V)      |
|              GND  +----------------+  GND                   |
|           GPIO 8  +----------------+  SDA (I2C Data)        |
|           GPIO 9  +----------------+  SCL (I2C Clock)       |
|                   |                |                        |
|  [USB-C 5V IN]    |                |  Addr: 0x53 (ENS160)   |
|                   |                |        0x38 (AHT21)    |
+-------------------+                +------------------------+