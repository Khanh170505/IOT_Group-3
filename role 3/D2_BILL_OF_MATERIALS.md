# Bill of materials

Project: indoor air-quality monitor | Version: 0.1 | Date: 8 November 2026


Status: This bill of materials meets the course requirement to document the reference hardware design and its estimated cost. The team will deliver the project entirely through simulation and software, without purchasing or assembling physical hardware.


## Proposed physical BOM: one node

| ID | Component and decisive specification | Qty | Unit budget | Line total | Supply/price basis | Reason |
|---|---|---:|---:|---:|---|---|
| H01 | ESP32-C3 Super Mini development board, 4 MB flash, 2.4 GHz Wi-Fi, USB-C and accessible I2C GPIO | 1 | 68,000 | 68,000 | Nshop listing [S1]; listed out of stock when checked, so reference price only | Low-cost controller matching the intended C3 firmware target |
| H02 | ENS160 + AHT21 combined regulated breakout/module; ENS160 eCO2/AQI and AHT21 temperature/humidity; I2C | 1 | 195,000 | 195,000 | The Gioi Module listing [S2] | Provides all four agreed quantities in one purchased assembly |
| H03 | Enclosed USB power adapter, 5 V, at least 1 A, reputable source | 1 | 50,000 | 50,000 | Planning allowance; local electronics/phone-accessory supplier | Fixed indoor operation without a battery subsystem |
| H04 | USB-A to USB-C cable supporting data and power; connector matched to H01/H03 | 1 | 25,000 | 25,000 | Planning allowance | Firmware programming and USB power |
| H05 | Solderless breadboard, roughly 400 tie points | 1 | 25,000 | 25,000 | Planning allowance; local electronics supplier | Reversible bench assembly before a permanent build |
| H06 | Jumper-wire pack suitable for the selected board/module headers | 1 pack | 20,000 | 20,000 | Planning allowance | I2C, power and ground connections |
| H07 | Small ventilated enclosure | 1 | 40,000 | 40,000 | Planning allowance; local supplier or simple printed enclosure | Protects the installed node while allowing air exchange |
| H08 | Header pins and small mounting consumables | 1 set | 10,000 | 10,000 | Planning allowance; omit if already included | Completes mechanical/electrical assembly |
| H09 | Small bidirectional I2C level-shifter module, if the chosen breakout needs it | 1 reserved | 15,000 | 15,000 | Planning allowance; purchase only after board-level review | Reserves a simple solution if the module's bus is pulled to 5 V |
| | **Parts subtotal including H09 allowance** | | | **448,000** | | |
| | Delivery/small price-change allowance | | | **50,000** | Planning allowance; taxes may vary | |
| | **One-node planning total** | | | **498,000** | **Use approximately 500,000 VND in the report** | |




## Supplier references and price checks

| Ref | Listing | Observed information | How used |
|---|---|---|---|
| S1 | [Nshop ESP32-C3 Super Mini](https://nshopvn.com/product/kit-phat-trien-wifi-bluetooth-esp32-c3-super-mini/) | 68,000 VND; marked out of stock | Budget reference |
| S2 | [The Gioi Module ENS160 + AHT21](https://thegioimodule.com/cam-bien-chat-luong-nhiet-do-va-do-am-khong-khi-ens160-aht21-eco2-tvoc) | 195,000 VND; listed available; module input described as 5 V | Primary sensor budget reference |
| S3 | [Banlinhkien ENS160 + AHT21 listing](https://banlinhkien.com/cam-bien-chat-luong-khong-khi-tvoc-eco2-aqi-ens160-va-nhiet-do-do-am-ath21-p38420679.html) | 260,000 VND before VAT; listing identifies the combined module | Alternative supplier reference |



## Compatibility checks before purchase and power-on

- Confirm the exact board variant, USB connector, header inclusion and firmware pin mapping. A Wokwi C3 development-board model can validate controller code but is not proof that a purchased Super Mini has identical board wiring.
- Select a regulated breakout rather than a bare ENS160 IC. A seller's 5 V module rating must not be applied to the raw chip's VDD pin.
- Obtain the breakout schematic or confirm its I2C pull-up voltage. Keep the ESP32-C3 side at 3.3 V logic; use the reserved level shifter if needed. Decide the final wiring in D4.
- Verify both sensor addresses on the actual bus, identify warm-up/invalid states and compare readings with a reasonable reference instrument where available.
- Keep the sensor ventilated and separate it from controller/supply heat. Physical accuracy and placement validation belong to the later hardware phase.



## Optional spares

| Spare | Qty | Budget |
|---|---:|---:|
| ESP32-C3 board | 1 | 68,000 |
| ENS160 + AHT21 module | 1 | 195,000 |
| **Optional spare subtotal** | | **263,000** |

One node plus these optional spares is approximately 761,000 VND using the same reference prices and base allowance. Spares are not included in the 498,000 VND one-node total. A spare controller is useful for later debugging; a spare sensor can be bought when the physical phase starts if the budget permits.


