# BATANGAN GRID v3.0 — 38-PIN ESP32 VISUAL PERFBOARD WIRING GUIDE

> **38-Pin `ESP32-WROOM-32` (`19 × 2` Pins) · Zero Custom PCB Needed · `7 × 9 cm` Perfboard (`2.54 mm` Grid) · Fits Inside `158 × 90 × 60 mm` Waterproof Enclosures · Halo-Free Build**

This handbook translates both **Bundok** and **Kapatagan** from custom 4-layer PCBs onto standard through-hole **perfboards ("boards with just holes")** wired for your **38-pin ESP32 (`ESP32-WROOM-32` / `ESP32-DevKitC V4`, 19 pins per side)**.

Because a 38-pin DevKit already includes USB-C/Micro-USB, the USB-UART bridge (`CP2102`/`CH340`), `3.3 V` regulator, `EN/BOOT` buttons, and RF antenna shielding, every tiny QFN/0603 SMD part from the custom PCB disappears. All analog readings stay strictly on **`ADC1`** (`VP/GPIO36`, `VN/GPIO39`, `GPIO34`) so ESP-NOW and Wi-Fi never interfere.

> [!WARNING]
> **Five Critical Rules Specific to the 38-Pin ESP32 (Read Before Soldering!)**
> 1. **NEVER connect anything to `GPIO6–11` (`Pins 16–18` and `Pins 20–22`)** — those pins are wired internally to the module's SPI flash memory and will crash or brick boot.
> 2. **Leave `GPIO12` (`Pin 13`) completely unconnected** — pulling `GPIO12` high at power-up sets the wrong internal flash voltage and prevents booting.
> 3. **Keep `TX0` (`Pin 35`) and `RX0` (`Pin 34`) free** so USB code flashing and Serial Monitor stay glitch-free.
> 4. **Leave `Pin 32` empty (`GND` on `Pin 14` & `Pin 38` only)** — on official `ESP32-DevKitC V4` 38-pin boards, Pin 32 is `NC` (not connected), whereas `Pin 14` and `Pin 38` are universally `GND`.
> 5. **Watch `Pin 30` vs `Pin 29` on Kapatagan:** Ultrasonic `ECHO` (`GPIO18`) is **`Pin 30`** (`Pin 29` next to it is `GPIO5`).

---

## 1. Visual Guide: All Other Components Needed (Besides ESP32 & Sensors)

![Batangan Grid v3.0 — 38-Pin ESP32 Perfboard Parts Guide](./docs/images/perfboard/perfboard_parts_visual_guide.png)

### Complete Through-Hole Shopping List (Per Node & Combined)

| Category | Exact Component / Spec | Bundok | Kapatagan | Combined (`2 Nodes`) | Notes / Visual Cue |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Main Board** | Double-sided FR4 perfboard **`7 × 9 cm`** (`24 × 32` holes, `2.54 mm` pitch) | 1 | 1 | **2 pcs** | Roomy for 38-pin ESP32 (`70 mm` width fits snugly in tray; `6×8 cm` also fits w/ tight edge wiring) |
| **MCU Sockets** | `2.54 mm` Female Pin Header strips (`1×40` breakaway) | 2 | 2 | **4 strips** | Cut **two `19-pin` strips per node** so the 38-pin ESP32 unplugs safely |
| **Sensor Plugs** | `JST-XH 2.54 mm` headers & housings (`2P`, `3P`, `4P`, `8P`) or `2.54 mm` screw terminals | 1 set | 1 set | **1 assortment kit** | `JST-XH` matches perfboard `2.54 mm` spacing (`JST-SH 1.0 mm` does NOT fit!) |
| **Power Module** | **`5 V 2 A` 18650 UPS / Charger-Boost board** (`MH-CD42` / dual `TP4056 + boost`) | 1 | 1 | **2 pcs** | Charges 18650 from USB-C/Solar and feeds clean `+5 V` into **Pin 19 (`5V/VIN`)** |
| **Battery Sled** | Single `18650` holder + `3000 mAh` protected `18650` cell | 1 | 1 | **2 sets** | Seats right beside the perfboard inside [`internal_electronics_tray.stl`](./cad/shared_3d/internal_electronics_tray.stl) |
| **Solar Diode** | **`1N5819`** (or `1N5822`) Schottky diode | 1 | Opt | **2 pcs** | Silver stripe faces **toward** `UPS IN+`; prevents night battery drain |
| **Power Switch** | Mini SPDT/SPST slide or toggle switch (`1 A`) | 1 | 1 | **2 pcs** | Main battery cut-off switch |
| **Bulk Capacitor** | **`470 µF 10 V`** (or `16 V`) radial electrolytic | — | **1** | **1 pc** | **Mandatory on Kapatagan:** white **`-` stripe** MUST go to `GND` next to `ESP32-CAM` |
| **Filter Caps** | **`10 nF` (`103`)** ceramic disc | 6 | 2 | **8 pcs** | Optical RC glitch filters on `5×` wind + `2×` rain `TCRT5000` + `ZMPT101B` |
| **Decoupling Caps** | **`100 nF` (`104`)** ceramic disc | 3 | 3 | **6 pcs** | Non-polarized filtering on `VP (VBAT)`, `IO34 (MQ135)`, `3.3V`/`5V` rails |
| **Resistors (`1/4 W`)** | **`1 kΩ`** *(Brown-Black-Red-Gold)* | 6 | 3 | **9 pcs** | `5×` wind TCRT + `2×` rain TCRT + `IO2` Green LED + switch base |
| | **`4.7 kΩ`** *(Yellow-Violet-Red-Gold)* | 2 *(opt)* | 2 *(opt)* | **4 pcs** | `I²C` pull-ups on `IO21/22` (skip if breakouts already include pull-ups) |
| | **`10 kΩ`** *(Brown-Black-Orange-Gold)* | 4 | 2 | **6–8 pcs** | Top of `5V→3.3V` dividers + `DHT22` pull-up + switch pull-up + `SW1` |
| | **`15 kΩ`** *(Brown-Green-Orange-Gold)* | 2 | — | **2 pcs** | Bottom of Bundok `VN` (`ZMPT`) & `IO34` (`MQ135`) dividers (`5V → 3.00V`) |
| | **`18 kΩ`** *(Brown-Gray-Orange-Gold)* | — | 1 | **1 pc** | Bottom of Kapatagan `IO18` (`Pin 30 ECHO`) divider (`5V → 3.21V`) |
| | **`100 kΩ`** *(Brown-Black-Yellow-Gold)* | 4 | 4 | **8 pcs** | `1:1` `VBAT` divider on **`Pin 3 (VP)`** + switch `GPIO25` pulldowns |
| **High-Side Switch** | **`2N2222A`** NPN (`TO-92`) + **`IRF9540N`** / **`FQP27P06`** P-MOSFET (`TO-220`) | 1 set | 1 set | **2 sets** | Driven by **`Pin 9 (GPIO25)`** to switch `+5 V` to `MQ135` (Bundok) / `ESP32-CAM` (Kapatagan) |
| **UI & Standoffs** | `3 mm` Green LED + `6×6 mm` Tactile `SW1` + `4× M3×5` spacers/node + `22 AWG` wire | 1 set | 1 set | **2 sets** | Single minimal heartbeat LED on **`Pin 24 (GPIO2)`** (Halo-free) |

---

## 2. Physical Pin #1–#38 Quick-Lookup Map (Count Directly Off Your Board!)

Hold your **38-pin ESP32 chip-side UP** with the **USB connector on the LEFT** and the **WROOM Metal Shield / Antenna on the RIGHT**:

| Top Row (`Pin 19` Left → `Pin 1` Right) | Function (Bundok / Kapatagan) | Bottom Row (`Pin 20` Left → `Pin 38` Right) | Function (Bundok / Kapatagan) |
| :---: | :--- | :---: | :--- |
| **Pin 19 (`5V/VIN`)** | **Wire to `+5V Bus`** *(from 5V UPS)* | Pin 20 (`CLK / IO6`) | *SPI Flash — DO NOT CONNECT* |
| Pin 18 (`CMD / IO11`) | *SPI Flash — DO NOT CONNECT* | Pin 21 (`SD0 / IO7`) | *SPI Flash — DO NOT CONNECT* |
| Pin 17 (`SD3 / IO10`) | *SPI Flash — DO NOT CONNECT* | Pin 22 (`SD1 / IO8`) | *SPI Flash — DO NOT CONNECT* |
| Pin 16 (`SD2 / IO9`) | *SPI Flash — DO NOT CONNECT* | Pin 23 (`IO15`) | Spare *(keep clean at boot)* |
| **Pin 15 (`IO13`)** | **Bundok:** `Vane D3` (`1k+10n`) / Kap: — | **Pin 24 (`IO2`)** | **Both:** Green LED (`1k → GND`) |
| **Pin 14 (`GND`)** | **Wire to `GND Bus`** | **Pin 25 (`IO0`)** | **Both:** `SW1` (`Set north` / `Zero river`) |
| Pin 13 (`IO12`) | *Boot Strap — LEAVE EMPTY* | Pin 26 (`IO4`) | Spare *(ADC2)* |
| **Pin 12 (`IO14`)** | **Bundok:** `Vane D2` (`1k+10n`) / Kap: — | **Pin 27 (`IO16`)** | **Bundok:** `DHT22 DATA` (`+10k PU`) / Kap: — |
| **Pin 11 (`IO27`)** | **Bundok:** `Vane D1` (`1k+10n`) / Kap: — | **Pin 28 (`IO17`)** | **Kapatagan:** `JSN-SR04T TRIG` / Bun: — |
| **Pin 10 (`IO26`)** | **Bundok:** `Vane D0` (`1k+10n`) / Kap: — | Pin 29 (`IO5`) | *Spare (skip to avoid miswiring ECHO!)* |
| **Pin 9 (`IO25`)** | **Both:** High-Side `SW 5V` (`MQ135`/`CAM`) | **Pin 30 (`IO18`)** | **Kapatagan:** `JSN ECHO` (`10k/18k Div`) / Bun: — |
| **Pin 8 (`IO33`)** | **Kapatagan:** `Rain Prox R` (`1k+10n`) / Bun: — | Pin 31 (`IO19`) | Spare |
| **Pin 7 (`IO32`)** | **Kapatagan:** `Rain Prox L` (`1k+10n`) / Bun: — | Pin 32 (`NC`) | *May be NC on V4 — LEAVE EMPTY* |
| **Pin 6 (`IO35`)** | **Bundok:** `Anemo Speed` (`1k+10n`) / Kap: — | **Pin 33 (`IO21`)** | **Both:** **`I²C SDA`** (`BMP280` + `BH1750`) |
| **Pin 5 (`IO34`)** | **Bundok:** `MQ135 ADC1` (`10k/15k Div`) / Kap: — | Pin 34 (`RX0 / IO3`) | *USB Serial — DO NOT CONNECT* |
| **Pin 4 (`VN / IO39`)** | **Bundok:** `ZMPT101B ADC1` (`10k/15k Div`) / Kap: — | Pin 35 (`TX0 / IO1`) | *USB Serial — DO NOT CONNECT* |
| **Pin 3 (`VP / IO36`)** | **Both:** `VBAT ADC1` (`100k/100k + 100n`) | **Pin 36 (`IO22`)** | **Both:** **`I²C SCL`** (`BMP280` + `BH1750`) |
| Pin 2 (`EN`) | *Internal Pull-up — Leave Empty* | Pin 37 (`IO23`) | Spare |
| **Pin 1 (`3V3`)** | **Wire to `+3.3V Bus`** *(sensors logic)* | **Pin 38 (`GND`)** | **Wire to `GND Bus`** |

---

## 3. Fitting Inside Your `158 × 90 × 60 mm` Waterproof Junction Box

![158x90x60 mm IP65 Enclosure Fit Study for 7x9 cm Perfboard Build](./docs/images/perfboard/perfboard_enclosure_fit.png)

- Inside [`internal_electronics_tray.stl`](./cad/shared_3d/internal_electronics_tray.stl) (`144 × 76 mm` outer), the open inner tray cavity before the divider wall is **`104.5 × 71.0 mm`** (`98 × 68 mm` nominal PCB zone):
  - **`7 × 9 cm` (`70 × 90 mm`) Perfboard:** Length (`90 mm`) drops right in easily; width (`70 mm` vs `71 mm` rim) is a **snug fit** — if your printer's corner fillet is tight, file/sand `~1 mm` off the 4 corners of the perfboard so it drops flat onto `5 mm` M3 standoffs. *(Or choose `6 × 8 cm` if you want extra wall margin at the cost of tighter soldering space.)*
- Total vertical stack height (`tray + standoff + perfboard + female header + 38-pin DevKit` ≈ **`28 mm`**) leaves **`~26 mm` of vertical clearance** below the IP65 lid & black TPU gasket.
- Orient the **USB port LEFT** (toward the junction box wall) and the **WROOM antenna RIGHT** into open space away from the steel `18650` battery body.

---

> [!TIP]
> **Combined 2-Board Printable Poster:** Open [`final_all_2_green_pcbs.png`](./docs/images/perfboard/final_all_2_green_pcbs.png) to view **both Node A (`Bundok`) and Node B (`Kapatagan`) green `7 × 9 cm` perfboards side-by-side** with exact `(C, R)` hole coordinates and `W1..W13` / `W1..W9` step-by-step jumper wire tables.

## 4. Node A (`Bundok`) — `7 × 9 cm` Perfboard Map & Checklist

![Bundok Node 38-Pin ESP32 7x9 cm Perfboard Map](./docs/images/perfboard/perfboard_bundok_layout.png)

- [ ] **Power Buses (`22 AWG` solid wire):** Solder **Top Row = `+5V` (Red)**, **Second Row = `+3.3V` (Orange)**, **Bottom Row = `GND` (Black)**.
- [ ] **Two `19-Pin` Female Headers (`C5..C23`, `10` intervals apart = `25.4 mm`):** Wire **Pin 19 (`5V`)** → `+5V`, **Pin 1 (`3V3`)** → `+3.3V`, and **Pins 14 & 38 (`GND`)** → `GND Bus`. Leave `Pins 2, 13, 16–18, 20–22, 32, 34, 35` completely open.
- [ ] **UPS & Solar:** `5V UPS OUT+` → `+5V Bus`; `OUT-` → `GND Bus`. Solder `1N5819` diode from Solar `+` with **silver stripe toward `UPS IN+`**.
- [ ] **`VBAT` Monitor (`Pin 3: VP/IO36`):** `100 kΩ` (`18650 B+ → Pin 3`), `100 kΩ` (`Pin 3 → GND`), `100 nF` (`Pin 3 → GND`).
- [ ] **`5×` Wind IR Proximity (`TCRT5000` @ `+3.3 V`):** Wire sensor `DO` → `1 kΩ` series resistor → **`Pin 6 (IO35, Speed)`**, **`Pin 10 (IO26, D0)`**, **`Pin 11 (IO27, D1)`**, **`Pin 12 (IO14, D2)`**, **`Pin 15 (IO13, D3)`**, with one **`10 nF`** cap from each ESP32 pin to `GND`.
- [ ] **Analog `5 V → 3.0 V` Dividers (`ADC1`):**
  - `ZMPT101B` (`+5V` powered, **12 V AC isolated bench rig ONLY**): `OUT` → `10 kΩ` → **`Pin 4 (VN/IO39)`** → `15 kΩ` → `GND` (+ `10 nF` to `GND`).
  - `MQ135` (`GPIO25 SW_5V` powered): `AO` → `10 kΩ` → **`Pin 5 (IO34)`** → `15 kΩ` → `GND` (+ `100 nF` to `GND`).
- [ ] **Bosch `BMP280` (`0x76`) + `BH1750` (`0x23`) + `DHT22`:** Share **`Pin 33 (IO21 SDA)`** and **`Pin 36 (IO22 SCL)`** (`+3.3 V` powered). Wire `DHT22` `DATA` → **`Pin 27 (IO16)`** (+ `10 kΩ` pull-up to `+3.3 V` if bare 4-pin).
- [ ] **LED & User Button:** **`Pin 24 (IO2)`** → `1 kΩ` → Green LED (`+A` long leg) → `GND`; optional `SW1` from **`Pin 25 (IO0)`** to `GND`.

---

## 5. Node B (`Kapatagan`) — `7 × 9 cm` Perfboard Map & Checklist

![Kapatagan Node 38-Pin ESP32 7x9 cm Perfboard Map](./docs/images/perfboard/perfboard_kapatagan_layout.png)

- [ ] **Power Buses & Two `19-Pin` Headers:** Identical to Bundok (`Pin 19→+5V`, `Pin 1→+3V3`, `Pins 14 & 38→GND`).
- [ ] **`VBAT` Monitor (`Pin 3: VP/IO36`):** `100 kΩ / 100 kΩ` divider + `100 nF` to `GND`.
- [ ] **`2×` Dry Rear Rain Proximity (`TCRT5000` @ `+3.3 V`):** Left `DO` → `1 kΩ` → **`Pin 7 (IO32)`** (+ `10 nF` to `GND`); Right `DO` → `1 kΩ` → **`Pin 8 (IO33)`** (+ `10 nF` to `GND`).
- [ ] **Bosch `BMP280` (`0x76`):** Wire to **`Pin 33 (IO21 SDA)`** and **`Pin 36 (IO22 SCL)`** (`+3.3 V` powered) for dual-node `ΔP` & local ultrasonic temperature compensation.
- [ ] **Ilog Ultrasonic `AJ-SR04M / JSN-SR04T` (`+5 V` powered):**
  - `TRIG` ← **`Pin 28 (IO17)`** direct (`3.3 V` drive).
  - **`ECHO` Divider (`5 V → 3.21 V`):** `ECHO` → **`10 kΩ`** → **`Pin 30 (IO18)`** → **`18 kΩ`** → `GND`. *(Double-check it's Pin 30, not Pin 29!)*
- [ ] **Eye `ESP32-CAM` Switched `+5 V` + `470 µF` Anti-Brownout:**
  - Build `2N2222A + IRF9540N` high-side switch controlled by **`Pin 9 (GPIO25)`**.
  - Solder **`470 µF 10 V`** (`-` white stripe to `GND`, `+` long leg to Switched `+5V`) + **`100 nF`** directly across `J7` (`ESP32-CAM 5V / GND`).
- [ ] **LED & User Button:** **`Pin 24 (IO2)`** → `1 kΩ` → Green LED → `GND`; optional `SW1` on **`Pin 25 (IO0)`** → `GND`.

---

## 6. Subcircuits & Mandatory Pre-Power Multimeter Check

![Critical 38-Pin ESP32 Subcircuits & Target Voltages](./docs/images/perfboard/perfboard_subcircuits_closeup.png)

Perform every check below **BEFORE plugging in your 38-pin ESP32 or `ESP32-CAM`**:

1. **Short-Circuit Check (`Ω`):** Confirm `> 1 kΩ` between `+5V Bus` & `GND`, `+3.3V Bus` & `GND`, and `+5V` & `+3.3V`.
2. **UPS Power & Capacitor Polarity (`DC V`):** Power the `5V UPS` alone and confirm `+5V Bus = 4.9–5.1 V`. Verify `470 µF` white `-` stripe sits cleanly on `GND`.
3. **5 V → 3.3 V Divider Safety Verification:** Touch a temporary jumper from `+5V Bus` to the sensor-side input of each divider and confirm the empty ESP32 socket hole measures **`≤ 3.25 V`**:
   - Bundok **`Pin 4 (VN)`** & **`Pin 5 (IO34)`**: **`3.00 V`** (`10 kΩ / 15 kΩ`)
   - Kapatagan **`Pin 30 (IO18 ECHO)`**: **`3.21 V`** (`10 kΩ / 18 kΩ`)
   - Both **`Pin 3 (VP)`** at `4.2 V` battery: **`2.10 V`** (`100 kΩ / 100 kΩ`)
4. **High-Side Switch (`Pin 9 / GPIO25`):** With `Pin 9` open (`100 kΩ` pulldown keeps transistor OFF), switched `5 V` header reads **`0.0 V`**. Jumper `Pin 1 (+3.3V)` briefly to `Pin 9` and confirm switched `5 V` jumps cleanly to **`~5.0 V`**.
5. **Insert 38-Pin ESP32 & Verify:** Cut power, seat your **38-pin ESP32** firmly (**USB left / Pin 19 = `+5V`, Pin 1 = `+3.3V`, Pin 38 = `GND`**), power ON, confirm `BMP280` (`0x76`, Chip ID `0x58`), then plug in your `JST-XH` sensor harnesses!

> **Firmware Update Note:** When compiling firmware for the **38-pin `ESP32-WROOM-32`** perfboard build instead of the `ESP32-S3` custom PCB, map board pins to `VBAT=36`, `ZMPT=39`, `MQ135=34`, `WIND_SPD=35`, `WIND_D0..3={26,27,14,13}`, `DHT=16`, `RAIN_L=32`, `RAIN_R=33`, `TRIG=17`, `ECHO=18`, `SDA=21`, `SCL=22`, `SW_5V=25`, `LED=2`, `BTN=0`. Ready-to-flash Kapatagan tipping bucket + dual IR proximity + Eye `ESP32-CAM` sketches (plus a wiring & flashing guide) live in [`firmware/README.md`](./firmware/README.md) ([`kapatagan_main_38pin.ino`](./firmware/kapatagan_main_38pin/kapatagan_main_38pin.ino) · [`kapatagan_eye_cam.ino`](./firmware/kapatagan_eye_cam/kapatagan_eye_cam.ino)).

---

*Continue to [`ASSEMBLY_AND_SENSOR_SETUP_GUIDE.md`](./ASSEMBLY_AND_SENSOR_SETUP_GUIDE.md) for the step-by-step 3D parts assembly, bearing installation, and sensor setup manual, or return to [`BATANGAN_GRID_MASTER_REFERENCE.md`](./BATANGAN_GRID_MASTER_REFERENCE.md) for full system specifications.*
