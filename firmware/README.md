   # Batangan Grid v3.0 — Tipping Bucket, Dual Rain Proximity & Eye Camera Firmware

## Should You Wire Everything to a New 38-Pin ESP32 or the Same ESP32-CAM?

**Short answer:** **Use a dedicated 38-pin `ESP32-WROOM-32` (`Option A`) as your main board and keep the `AI-Thinker ESP32-CAM` strictly as the switched Eye camera.** Wire them together using **only 2 power wires (`SW_5V` and `GND`)** — snapshots travel over Wi-Fi (`BatanganGrid-Demo`).

Why putting everything on a single `AI-Thinker ESP32-CAM` fails for the full Kapatagan node:
- On an `AI-Thinker ESP32-CAM`, the **OV2640 camera + PSRAM already use `GPIO0, 5, 16, 18, 19, 21, 22, 23, 25, 26, 27, 32, 34, 35, 36, 39`**.
- That leaves **zero `ADC1` pins** (`VBAT`), **zero hardware `I²C` pins** (`BMP280`), and **conflicts with `JSN-SR04T` (`GPIO17/18`)**, while `GPIO4` fires the blinding Flash LED and `GPIO12` breaks booting if pulled high.
- Only `GPIO12`, `GPIO13`, `GPIO14`, and `GPIO15` are available (and **only** when the microSD slot is empty; `GPIO12` MUST stay `LOW` at boot via a divider's ground leg).

| Architecture Option | Included Sketches | Sensors Supported | Idle Camera Draw | Recommendation |
| :--- | :--- | :--- | :---: | :--- |
| **Option A (Recommended):** New **38-Pin ESP32** + Switched **ESP32-CAM** | [`kapatagan_main_38pin.ino`](./kapatagan_main_38pin/kapatagan_main_38pin.ino) + [`kapatagan_eye_cam.ino`](./kapatagan_eye_cam/kapatagan_eye_cam.ino) | `2×` Rain Prox + `BMP280` + `JSN-SR04T` Ultrasonic + `VBAT` + Switched `ESP32-CAM` | **`0 mA`** *(switched via `GPIO25`)* | **Full Node B Perfboard Build** |
| **Option B (Bench Fallback):** Single **ESP32-CAM Only** | [`standalone_cam_rain_demo.ino`](./standalone_cam_rain_demo/standalone_cam_rain_demo.ino) | `2×` Rain Prox + **`AJ-SR04M` Ultrasonic** + `OV2640` Camera *(no `BMP280`, `VBAT`, or SD)* | Always powered (`~80–160 mA`) | Rain + Ultrasonic + Camera bench node without extra ESP32 |

---

## Option A Wiring: 38-Pin ESP32 (`Kapatagan`) + Switched `ESP32-CAM`

![Option A Wiring: 38-Pin ESP32 + Dual Rain Prox + Switched ESP32-CAM](../docs/images/perfboard/rain_cam_option_a_38pin.png)

This also matches [`PERFBOARD_WIRING_GUIDE.md`](../PERFBOARD_WIRING_GUIDE.md) and the full top-down hole map in [`perfboard_kapatagan_layout.png`](../docs/images/perfboard/perfboard_kapatagan_layout.png) pin-for-pin:

![Node B Kapatagan Top-Down 38-Pin Perfboard Map](../docs/images/perfboard/perfboard_kapatagan_layout.png)

### 1. Dry Dual-Proximity Rain Cartridge (`J4 RAIN PROX` → `2× TCRT5000 / HW-201`)

| Sensor Wire | Connects To | Conditioning / Notes |
| :--- | :--- | :--- |
| Both `VCC` pins | **`+3.3V Bus`** *(38-pin `Pin 1`)* | Never power `TCRT5000` at `5 V` if wiring directly to `GPIO32/33` |
| Both `GND` pins | **`GND Bus`** *(38-pin `Pin 14` / `Pin 38`)* | Common ground with perfboard |
| Left Bucket `DO` | **`GPIO32` (`Physical Pin 7`)** | Via **`1 kΩ`** series resistor + **`10 nF`** cap to `GND` |
| Right Bucket `DO` | **`GPIO33` (`Physical Pin 8`)** | Via **`1 kΩ`** series resistor + **`10 nF`** cap to `GND` |

### 2. High-Side `SW_5V` Switch (`GPIO25`) + `ESP32-CAM` (`J7`)

| Signal / Part | Connects From | Connects To |
| :--- | :--- | :--- |
| **`GPIO25` (`Physical Pin 9`)** | `100 kΩ` pulldown to `GND` + `1 kΩ` base resistor | **`2N2222A` Base (`B`)** (`E → GND`, `C → IRF9540N Gate`) |
| **`IRF9540N` P-MOSFET** | `Source (S)` → **`+5V Bus`**, `10 kΩ` across `S–G` | `Drain (D)` → **`J7 Pin 1 (SW_5V)`** |
| **Anti-Brownout Caps** | Placed right across **`J7`** pins | **`470 µF 10 V`** *(white `–` stripe to `GND`!)* + **`100 nF`** ceramic |
| **To `ESP32-CAM` (`J7`)** | `J7 Pin 1 (SW_5V)` & `J7 Pin 2 (GND)` | **`ESP32-CAM 5V` & `GND`** **(ONLY 2 WIRES — no signal wires!)** |

### 3. Onboard Status & Button (38-Pin ESP32)

- **`GPIO2` (`Physical Pin 24`)** → `1 kΩ` → Green LED (`+A`) → `GND` *(blinks fast when camera is powered/jammed, 1 Hz normal)*
- **`GPIO0` (`Physical Pin 25`)** → Tactile `SW1` → `GND` *(**short press:** capture snapshot now; **hold `3 s`:** reset rainfall counter & clear faults)*

---

## Option B Wiring: Standalone Single `AI-Thinker ESP32-CAM` (`Rain Prox + AJ-SR04M`)

![Option B Wiring: Standalone Single ESP32-CAM + Rain Prox + AJ-SR04M](../docs/images/perfboard/rain_cam_option_b_standalone.png)

> [!WARNING]
> **Critical Option B Safety Rules (Read Before Power-On!):**
> 1. **Leave the microSD card slot EMPTY** because `GPIO12, 13, 14, 15` share the SD socket lines.
> 2. **MANDATORY `10 kΩ / 18 kΩ` divider on `AJ-SR04M ECHO → GPIO12`:** Steps the `5 V` echo pulse down to **`3.21 V`**, and the **`18 kΩ` ground leg holds `GPIO12` safely `LOW (0.00 V)` at boot** so flash voltage selection (`3.3 V`) never fails. Never connect `5 V ECHO` directly!
> 3. **NEVER wire sensors to `GPIO0` (flash strap), `GPIO2` (upload strap), `GPIO4` (Flash LED), or `GPIO16` (PSRAM CS).**

| Connection | ESP32-CAM Pin | Notes |
| :--- | :--- | :--- |
| Main Power Input | **`5V` & `GND`** | Regulated `5 V 2 A` + **`470 µF 10 V`** *(white `–` stripe → `GND`)* + `100 nF` across `5V/GND` |
| `2× TCRT5000` Power | **`3.3V` (`VCC` out) & `GND`** | Powers both optical rain proximity modules at `3.3 V` |
| Left Bucket `DO` | **`GPIO13`** | Via `1 kΩ` series resistor + `10 nF` to `GND` |
| Right Bucket `DO` | **`GPIO14`** | Via `1 kΩ` series resistor + `10 nF` to `GND` |
| **`AJ-SR04M` Power** | **`5V` & `GND`** | Mode 0 default (no resistor soldered on `R19` pad) |
| **`AJ-SR04M TRIG`** | **`GPIO15`** *(direct)* | `3.3 V` output pulse triggers `AJ-SR04M` cleanly |
| **`AJ-SR04M ECHO`** | **`GPIO12`** *(via divider!)* | **`ECHO` → `10 kΩ` → `GPIO12` → `18 kΩ` → `GND`** (`≤ 3.21 V`, `LOW` at boot) |

---

## Flashing Instructions (Arduino IDE 2.x + `esp32` Core)

Zero third-party libraries are required — only built-in ESP32 Arduino Core headers (`WiFi.h`, `WebServer.h`, `Preferences.h`, `esp_camera.h`).

1. **For the 38-Pin ESP32 ([`kapatagan_main_38pin.ino`](./kapatagan_main_38pin/kapatagan_main_38pin.ino)):**
   - **Board:** `ESP32 Dev Module`
   - **Upload Speed:** `921600` (or `115200` if cable is long)
   - Plug in USB directly, click **Upload**, and open Serial Monitor at **`115200 baud`**.
2. **For the AI-Thinker `ESP32-CAM` ([`kapatagan_eye_cam.ino`](./kapatagan_eye_cam/kapatagan_eye_cam.ino) or Option B [`standalone_cam_rain_demo.ino`](./standalone_cam_rain_demo/standalone_cam_rain_demo.ino)):**
   - **Board:** `AI Thinker ESP32-CAM`
   - **PSRAM:** `Enabled` *(recommended for `SVGA 800×600`; sketch auto-falls back to `VGA` if unavailable)*
   - **Partition Scheme:** `Huge APP (3MB No OTA/1MB SPIFFS)`
   - **Using `ESP32-CAM-MB` carrier:** Snap board in, click **Upload** (auto-resets).
   - **Using an FTDI / USB-TTL adapter:** Connect `5V`, `GND`, `U0T ↔ RX`, `U0R ↔ TX`, **jumper `IO0` to `GND` before powering up**, click **Upload**, then **remove the `IO0–GND` jumper** and press `RST`.

---

## Bench Verification Checklist

1. **Verify Optical Reflection Polarity:** Power the sensors without tipping and gently wave white paper `~3 mm` in front of each `TCRT5000`. Check Serial Monitor (`[STAT] L=1 R=0`):
   - At `-6°` Left rest, it must read **`L=1 R=0 [LEFT (-6 deg)]`**.
   - At center balance (`0°`), both read **`0 | 0 [MID (0 deg)]`**.
   - At `+6°` Right rest, it must read **`L=0 R=1 [RIGHT (+6 deg)]`**.
   - *If inverted (`0 | 0` at rest and `1 | 1` when clear), set `PROX_ACTIVE_LOW = false;` near line 47.*
2. **`50 mL` Syringe Test (`82.17 cm²` Funnel):** Drip `50 mL` steadily into the funnel; expect **`~30 tips` (`~6.08 mm`)**, triggering the **`YELLOW+`** rain band and auto-powering `GPIO25` (`SW_5V`) for the Eye snapshot (`<= 1/min`).
3. **`AJ-SR04M` River Column Bench Test (`Option B`):** Keep the ultrasonic transducer **`≥ 20 cm`** above water/floor (blind zone rejects `< 20 cm` as **`NO READING`**). Connect to `http://192.168.4.1`, click **`Zero River`**, then pour **`250 mL`** into the `Ø75 mm` tube (`≈ 5.7 cm` level rise over `~20 s`). Combining `50 mL` rain + `250 mL` river rise triggers the **`FLOOD WATCH (R2)`** banner and automatically snaps a fresh OV2640 photo!
4. **Open Live Dashboard:** Connect your phone/laptop to Wi-Fi **`BatanganGrid-Demo`** (password: **`batangan2026`**) and browse to **`http://192.168.4.1`** to view live tips, rate, L/R state, `AJ-SR04M` river level/rise, and the latest JPEG snapshot.
