# D4. Simulator wiring and reference hardware

## Installed configuration

The [Wokwi diagram](../firmware/diagram.json) contains one ESP32-C3 DevKitM-1 and the serial monitor. The [firmware](../firmware/src/main.cpp) generates the measurements. There is no physical installation, sensor bus, calibration result or measured gas concentration.

~~~text
ESP32-C3 TX  ---->  Serial monitor RX
ESP32-C3 RX  <----  Serial monitor TX
~~~

| Board pin | Simulator endpoint | Purpose |
|---|---|---|
| esp:TX | $serialMonitor:RX | Boot, sample, retry and acknowledgement logs |
| esp:RX | $serialMonitor:TX | Scenario and recovery commands |

## Future prototype only

[D2](D2_BILL_OF_MATERIALS%20By%20role%203.md) prices a Super Mini as a reference. The simulator uses a DevKitM-1. The following example has not been built. Verify the chosen board, breakout documentation, bus addresses, pull-ups and pin assignments before any physical work. It is outside the simulator acceptance test.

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
| `GPIO 8` | `SDA` | I2C Data | Proposed data pin, unused in simulation |
| `GPIO 9` | `SCL` | I2C Clock | Proposed clock pin, unused in simulation |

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
```
