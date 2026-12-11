# BATANGAN GRID v3.0 — Step-by-Step 3D Parts Assembly & Sensor Setup Guide

> **Complete Bench Build Manual:** Print Order · Mechanical Assembly · Optical & Environmental Sensor Setup · `38-Pin ESP32` Perfboard (`Option A`) & Standalone `ESP32-CAM` (`Option B`) · Flashing & Calibration Testing

![Batangan Grid v3.0 — Complete Two-Node Studio Setup](./docs/images/whole_setup_gallery.png)

This guide walks you from bare filaments and loose modules to two tested, weather-sealed **Batangan Grid v3.0** nodes (**Node A: Bundok** and **Node B: Kapatagan**) mounted onto your **`158 × 90 × 60 mm` IP65 ABS junction boxes**.

**Companion Documents:**
- **3D Print Files & Plate Checklist:** [`3D_PRINT_READY/PRINT_CHECKLIST.md`](./3D_PRINT_READY/PRINT_CHECKLIST.md) (`33` watertight STLs + `4` 1:1 optical templates)
- **Green Perfboard Wiring Maps (`38-Pin ESP32`):** [`PERFBOARD_WIRING_GUIDE.md`](./PERFBOARD_WIRING_GUIDE.md) · [`final_all_2_green_pcbs.png`](./docs/images/perfboard/final_all_2_green_pcbs.png)
- **Firmware & Flashing Guide (`Arduino IDE 2.x`):** [`firmware/README.md`](./firmware/README.md)
- **Full System Engineering Reference:** [`BATANGAN_GRID_MASTER_REFERENCE.md`](./BATANGAN_GRID_MASTER_REFERENCE.md)

> [!IMPORTANT]
> **Critical Bearing Size Correction (`3 × 8 × 4 mm`, NOT `608ZZ`):**
> Direct CAD pockets in `bundok_wind_bar_bottom.stl` and `bundok_wind_bar_top.stl` are **`Ø8.04 mm` OD** built around **`M3` stainless shafts**. You MUST buy **`4×` `3 × 8 × 4 mm` (`693ZZ` or `MR83ZZ`) miniature ball bearings** — `608ZZ` (`8 × 22 × 7 mm`) skate bearings will **not** fit.

---

## Phase 1 — Pre-Build Hardware, Fasteners & Sensors Check

Gather all non-printable hardware before starting prints so heat-set inserts, bearings, and sensor pockets can be test-fitted as parts come off the bed.

| Subsystem | Item / Specification | Qty | Where Used |
| :--- | :--- | :---: | :--- |
| **Enclosures** | `158 × 90 × 60 mm` (`R = 6 mm`) IP65 ABS waterproof junction boxes (owned) | **2** | Base enclosures for Bundok & Kapatagan (`146 × 78 mm` corner lid screws) |
| **Wind Bearings & Axles** | **`3 × 8 × 4 mm` (`693ZZ` / `MR83ZZ`)** miniature bearings + `M3` stainless shafts/screws + locknuts/washers | **4 brg / 2 ax** | Upper & lower pockets in `bundok_wind_bar_bottom` & `bundok_wind_bar_top` |
| **Bucket Pivot Axle** | `M3` stainless steel axle screw/pin + locknut | **1** | Pivot axis across `kapatagan_orig_tipping_bucket_legs.stl` |
| **Heat-Set Inserts & M3 Screws** | `M3` brass heat-set inserts + `M3 × 5 mm` spacers + `M3 × 8 / 10 mm` stainless screws | **1 pack** | `8×` tray PCB standoffs (`88 × 58 mm`), `4×` Bundok mast (`Ø32 mm` circle), `2×` Kapatagan rear prox cartridge (`X = ±26 mm`) |
| **Viewing Window & Sealant** | `78 × 46 × 2 mm` clear acrylic sheet + neutral-cure waterproof silicone / epoxy | **1 pane + tube** | Bonded inside Kapatagan sleeve window; seals dry cable conduit bores |
| **Ilog River Column** | `Ø75 mm` OD (`~450 mm` tall) clear acrylic/PVC tube + waterproof `cm` scale strip + optional bottom drain tap | **1 set** | Seats into `Ø75.6 mm` socket of `kapatagan_river_eye_dock.stl` |
| **Optical Baffle Finish** | Matte-black acrylic paint (or matte-black vinyl tape) | **1** | Darkens inside walls of white Bundok wind pods to block stray `940 nm` IR |
| **Kuryente `12 V AC` Panel** | Sealed **`12 V AC`** wall adapter + `Ø12.2 mm` barrel jack + `Ø7.2 mm` `10 kΩ` pot + `Ø6.2 mm` toggle switch | **1 set** | Mounts in `bundok_kuryente_side_panel.stl` (`Y = -20, 0, +20 mm`) |
| **IR Proximity Sensors** | `TCRT5000 / HW-201 / FC-51` (`32 × 14 × 8 mm`) optical reflective modules | **7** | `5×` Bundok (`4×` vane + `1×` anemo) + `2×` Kapatagan rear bucket |
| **Barometers (Dual)** | **Bosch `BMP280`** breakouts (`I²C 0x76`, verify Chip ID `0x58` — avoid BMP180/BME280) | **2** *(1 in Option B)* | Bundok central louver tower + Kapatagan left louver bay |
| **Bundok Sensors** | `BH1750` lux (`0x23`), `DHT22` (`AM2302`), `MQ135` air module, `ZMPT101B` AC module | **1 each** | Bundok collar pods & tray right-front bay |
| **Kapatagan Sensors** | `AJ-SR04M` or `JSN-SR04T` waterproof ultrasonic (`Ø22 mm` head) + `AI-Thinker ESP32-CAM` (`OV2640`) | **1 each** | Ilog top cap & Eye camera pod |
| **Main Controllers & Boards** | `2× 38-pin ESP32-WROOM-32` *(or single ESP32-CAM for Option B)* + `2× 7 × 9 cm` perfboards + UPS/18650/resistors/caps | **2 sets** | See [`PERFBOARD_WIRING_GUIDE.md`](./PERFBOARD_WIRING_GUIDE.md) |

> [!CAUTION]
> **Kuryente Bench Safety — `12 V AC` Isolated ONLY:**
> Never wire `120 V` or `230 V` mains into the 3D-printed box or `bundok_kuryente_side_panel.stl`. Use only a sealed **`12 V AC`** plug-in transformer (confirm AC output with a multimeter, not DC) for the bench rig.

---

## Phase 2 — Step-by-Step 3D Printing & Post-Processing (`3D_PRINT_READY/`)

All **`33` watertight STLs** and **`4` 1:1 optical templates** are pre-organized into 5 print folders inside [`3D_PRINT_READY/`](./3D_PRINT_READY/) matching filament type and slicer settings. Do **not** scale any STL (`100%` everywhere).

### Step 2.1 — Batch 1: Structural White PETG / ASA (`23 STLs`)
Folder: [`3D_PRINT_READY/01_WHITE_PETG_OR_ASA_STRUCTURAL/`](./3D_PRINT_READY/01_WHITE_PETG_OR_ASA_STRUCTURAL/)
- **Filament & Profile:** UV-stabilized White PETG (`240 °C` nozzle / `80 °C` bed) or ASA. Use `0.20 mm` layer height (`25–30%` infill) for structural collars/trays, **`0.16 mm`** (`35–50%` infill) for precision hubs/couplers/plugs.
- **Keep Supports Strictly Buildplate-Only (or None):** Zero internal supports inside rain funnel walls, louver slots, or tiny bearing/wire bores.
- **Included Physical Duplicates (Print Every File Once):**
  - `2×` trays: `internal_electronics_tray_1of2_Bundok.stl`, `..._2of2_Kapatagan.stl` (`144 × 76 mm`, flat down)
  - `2×` plug plates (`8` plugs total): `corner_screw_plugs_x4_plate_1of2_Bundok.stl`, `..._2of2_Kapatagan.stl`
  - `3×` balanced cups: `bundok_orig_AnemoFlyer_cup_1of3.stl`, `..._2of3.stl`, `..._3of3.stl` (**print all 3 in identical orientation** so rotor weight stays balanced)
- **Material Rule for Tipping Bucket:** `kapatagan_tipping_bucket_prox_MATTE_WHITE.stl` (`0.16 mm`, `20%` infill, no supports) **MUST be Matte White** so its rear vertical blade reflects `940 nm` IR strongly across the `3.3 mm` optical gap. Keep inner surfaces of `kapatagan_orig_funnel.stl` smooth so water beads off cleanly (`82.17 cm²` catch mouth).

### Step 2.2 — Batch 2: `100%` Infill Vane Counterweight (`1 STL`)
Folder: [`3D_PRINT_READY/02_WHITE_100PCT_INFILL_BALANCE/`](./3D_PRINT_READY/02_WHITE_100PCT_INFILL_BALANCE/)
- Slice `bundok_orig_VaneTip_100pct_INFILL.stl` (`40.48 × 13.00 × 19.50 mm`) separately in White PETG/ASA at `0.16 mm` with **mandatory `100%` rectilinear infill**. This mass balances the tail of `bundok_orig_Vane.stl` neutrally on its `3 × 8 × 4 mm` bearings.

### Step 2.3 — Batch 3: Black TPU 95A Lid Gaskets (`2 STLs`)
Folder: [`3D_PRINT_READY/03_BLACK_TPU_95A_GASKETS/`](./3D_PRINT_READY/03_BLACK_TPU_95A_GASKETS/)
- Print both `junction_box_lid_gasket_tpu_1of2_Bundok.stl` and `..._2of2_Kapatagan.stl` (`161.40 × 93.40 × 2.00 mm`) flat on a clean buildplate at **`25 mm/s`**, `0.20 mm` layers, `100%` infill / `3` perimeters, minimal/zero retraction.

### Step 2.4 — Batch 4: Dark Optical Baffles & Accent PETG (`6 STLs`)
Folder: [`3D_PRINT_READY/04_DARK_OR_ACCENT_PETG_PARTS/`](./3D_PRINT_READY/04_DARK_OR_ACCENT_PETG_PARTS/)
- Print in **Black / Dark Slate PETG** (dark pigment prevents stray `940 nm` IR scatter inside the rain sensor cartridge and prevents internal lens reflections around the camera):
  - `kapatagan_prox_sensor_cartridge.stl` (`0.16 mm`, `35%`, no supports — **MUST be dark opaque pigment**)
  - `kapatagan_eye_cam_pod.stl` (`0.20 mm`, `25%`, buildplate supports only for sun visor)
  - `bundok_kuryente_side_panel.stl` (`0.20 mm`, `30%`, no supports)
  - `kapatagan_funnel_debris_screen.stl` (`0.20 mm`, `30%`, no supports)
  - `bundok_nameplate.stl` & `kapatagan_nameplate.stl` (`0.16 mm`, `100%`, optional top filament swap for raised lettering)

### Step 2.5 — Batch 5: Optical Discs (`1 STL` + `4` 1:1 Templates)
Folder: [`3D_PRINT_READY/05_OPTICAL_DISC_2COLOR_SWAP/`](./3D_PRINT_READY/05_OPTICAL_DISC_2COLOR_SWAP/)
- **Wind Vane Gray-Code Disc (`Ø70.0 mm`, choose Option A or B):**
  - **2-Color 3D Print (`bundok_gray_code_disc_2color_SWAP_AT_0p8mm.stl`):** Slice at `0.16 mm` layers (`0.20 mm` first layer), `100%` infill, no supports. Insert an **`M600` filament swap at `Z = 0.80 mm`**: start in **Matte Black** (`Z = 0..0.8 mm` base) and swap to **Matte White** (`Z = 0.8..1.4 mm` raised Gray sectors).
  - **1:1 Printable Sticker (`gray_code_disc_1to1.svg` / `.png`):** Print at **`100%` scale (disable "Fit to Page")** on matte adhesive vinyl or matte cardstock, verify `Ø70.0 mm` outer ring with calipers, cut cleanly, and bond straight onto a flat disc / `bundok_vane_gray_disc_hub.stl`.
- **Anemometer 8-Stripe Speed Disc (`Ø46.0 mm`):** Print `anemo_8stripe_disc_1to1.svg` / `.png` at **`100%` scale** on matte vinyl/cardstock, verify `Ø46.0 mm`, cut out, and bond flat onto `bundok_anemo_speed_disc_hub.stl`.

### Step 2.6 — Post-Print Bench Preparation (Before Assembly)
1. **Clean supports & test fits:** Clear buildplate supports under Kapatagan's drain apron, window arch, dock bridge, and Bundok's louver overhangs. Confirm the `7 × 9 cm` perfboards drop cleanly onto the `88 × 58 mm` standoff pattern inside both trays (**sand `~1 mm` off the 4 perfboard corners** if the `71.0 mm` inner tray rim is snug).
2. **Press heat-set inserts:** Melt `M3` brass heat-set inserts flush into the 4 PCB standoffs of both trays (and pre-thread/clear `M3` holes in Bundok's collar mast flange and Kapatagan's rear shelf).
3. **Darken Bundok's white optical pods:** Paint the inside recessed wells of `bundok_wind_bar_bottom.stl` and the underside ceiling of `bundok_wind_bar_top.stl` with **matte-black acrylic paint** (keep bearing bores clean!) so `940 nm` IR never reflects off bare white plastic.
4. **Glaze Kapatagan's front viewing window:** Apply a thin waterproof bead of neutral-cure silicone inside the front window rebate of `kapatagan_enclosure_sleeve_window.stl` (`76 × 44 mm` opening) and press the **`78 × 46 × 2 mm` clear acrylic pane** flat from the inside. Let cure fully.

---

## Phase 3 — Shared Enclosure & Perfboard Prep (Both `158 × 90 × 60 mm` Boxes)

![Seamless 158x90x60 mm Junction Box Integration](./docs/images/junction_box_integration.png)

![Perfboard Fit Inside 158x90x60 mm Waterproof Enclosure](./docs/images/perfboard/perfboard_enclosure_fit.png)

1. **Solder & Pre-Test Both `7 × 9 cm` Green Perfboards First:**
   - Wire both boards using [`PERFBOARD_WIRING_GUIDE.md`](./PERFBOARD_WIRING_GUIDE.md) and [`final_all_2_green_pcbs.png`](./docs/images/perfboard/final_all_2_green_pcbs.png).
   - **Mandatory Pre-Power Multimeter Gate (BEFORE inserting either `38-pin ESP32`!):** Verify `> 1 kΩ` between `+5V`, `+3.3V`, and `GND`; verify `470 µF` white `-` stripe sits on `GND` on Kapatagan; verify `+5V` UPS output is `4.9–5.1 V`; jumper `+5V` temporarily to sensor divider inputs and confirm empty socket holes stay `≤ 3.25 V` (`3.00 V` at Bundok `VN/IO34`, `3.21 V` at Kapatagan `Pin 30 / IO18`, `2.10 V` at `Pin 3 / VP` on `4.2 V` battery); test `Pin 9 (GPIO25)` switch OFF = `0.0 V` and `3.3 V` test = `~5.0 V`.
   - Seat the `38-pin ESP32` firmly (**USB facing LEFT, WROOM antenna facing RIGHT**).
2. **Populate Both Internal Electronics Trays (`internal_electronics_tray_*.stl`):**
   - Mount each `7 × 9 cm` perfboard onto the 4 `M3 × 5 mm` spacers (left side of tray, USB port facing the tray's USB notch).
   - Press the protected `18650` battery holder into the right-rear cradle (`X = +36..+66 mm, Y = +6..+30 mm`), away from the ESP32 antenna.
   - Seat the `5 V UPS` board and node driver breakout (`ZMPT101B` on Bundok; `AJ-SR04M / JSN-SR04T` driver board on Kapatagan) inside the right-front bay (`X = +36..+68 mm, Y = -30..+4 mm`) and route/tidy wires through the 3 floor zip-tie slots.
3. **Cut Safe Lid Cable Pass-Throughs on Both Junction Box Lids:**
   - Before closing the lids permanently, drill/notch wire entry holes strictly **inside the central `128 × 62 mm` inner opening** of the collar footprint (`±73, ±39 mm` corner screw columns stay untouched!). Leave removable slack or `JST-XH` plugs inside so you can disconnect sensors if needed.
4. **Fit TPU Gasket & Dry-Fit Collars:**
   - Place `junction_box_lid_gasket_tpu_*.stl` (`2.0 mm` black seam) flat onto the perimeter shoulder of the closed box lid (`Z = 60..62 mm`).
   - Do **not** install `corner_screw_plugs_x4` until after bench calibration is finished — wait until final weatherproofing so corner lid screws stay accessible.

---

## Phase 4 — Node A (Bundok): 3D Assembly & Sensor Setup

![Bundok Node 3D Assembly & Subsystems](./docs/images/bundok_3d_assembly.png)

### Step 4.1 — Climate Collar Sensors (`bundok_junction_climate_collar.stl`)
1. **Central Louvered Tower (`BMP280` + `DHT22`):**
   - Seat **`BMP280` (`I²C 0x76`)** and **`DHT22`** (`AM2302`) inside the central sun-shaded louvered cavity (`45°` anti-drip tower rings), keeping both boards clear of touching plastic walls for free airflow.
   - Feed both cables down beside the central mast wire channel into the junction box:
     - `BMP280` → **`J5 I²C (4P)`** (`Pin 1: +3V3`, `Pin 2: GND`, `Pin 3: SDA/W6 → IO21`, `Pin 4: SCL/W7 → IO22`).
     - `DHT22` → **`J7 DHT22 (3P)`** (`Pin 1: +3V3`, `Pin 2: DATA/W8 → IO16` w/ `10 kΩ` pull-up, `Pin 3: GND`).
2. **Right Shoulder Pod (`BH1750` Ambient Lux `0x23`):**
   - Place `BH1750` face-up inside the right shoulder pod (`X = +48 mm`) directly under the `Ø16 mm` top window; seal the top opening with a small square of thin clear acrylic/clear weather tape so rain cannot drip onto the PCB.
   - Route its 4 wires through the collar's right wire tunnel (`+3V3`, `GND`, `SDA`, `SCL`) to share **`J5 I²C`** in parallel with `BMP280`.
3. **Thermally Isolated Left Wing Pod (`MQ135` Air Index):**
   - Seat `MQ135` inside the vented left pod (`X = -62 mm`). Its double air-gap bridge prevents its `~0.8 W` heater from warming the central `BMP280`/`DHT22`.
   - Route its 3 wires through the left wire tunnel to **`J8 MQ135 (3P)`** (`VCC → SW_5V / W2`, `GND → GND Bus`, `AO → 10 kΩ / 15 kΩ divider → W4 → Pin 5 / IO34`). *Never wire `MQ135 VCC` permanently to `5 V` if you need Eco sleep mode.*

### Step 4.2 — Kuryente `12 V AC` Bench Panel (`bundok_kuryente_side_panel.stl`)
1. Mount hardware from the outside/inside of `bundok_kuryente_side_panel.stl`:
   - `Y = -20 mm` (`Ø12.2 mm`): `12 V AC` barrel jack
   - `Y = 0 mm` (`Ø7.2 mm`): `10 kΩ` sag/swell potentiometer (knurled knob outside)
   - `Y = +20 mm` (`Ø6.2 mm`): Outage toggle switch
2. Wire the `12 V AC` jack through the outage toggle switch and series/divider `10 kΩ` pot to the **`ZMPT101B` AC input screw terminals**, route its sensor output into **`J9 ZMPT (3P)`** (`+5V`, `GND`, `OUT → 10 kΩ / 15 kΩ divider → W5 → Pin 4 / VN / IO39`), pass wires cleanly through a side hole masked behind the panel at `X = +79 mm`, and snap/seal the panel onto the right wall of Bundok's box.
3. **Bench Trim (`ZMPT101B` Blue Potentiometer):** With **`12 V AC` applied ONLY**, dial `ZMPT101B`'s blue multi-turn trimmer pot while watching serial ADC output until the AC sine wave swings cleanly without flat-topping (`0–5 V` module swing maps to `0–3.00 V` after the `10k/15k` perfboard divider).

### Step 4.3 — Optical Wind Crossbar (`7×` Mechanical/Optical Sub-Parts + `5× TCRT5000`)

![Proximity Sensing Detail — Staggered 4-Track Gray Vane, 8-Stripe Anemometer & Rear Rain Cartridge](./docs/images/proximity_sensing_detail.png)

1. **Press `4×` `3 × 8 × 4 mm` Bearings:**
   - Gently press `2×` `3 × 8 × 4 mm` bearings into the lower bosses (`Z = 5.5..10 mm`, `Ø8.04 mm`) of `bundok_wind_bar_bottom.stl` (one at Vane `X = 0`, one at Anemo `X = +200 mm`).
   - Press `2×` `3 × 8 × 4 mm` bearings into the upper bosses (`Ø8.04 mm`) of `bundok_wind_bar_top.stl`.
2. **Seat All `5×` `TCRT5000 / HW-201` Optical Modules (Facing UP):**
   - Insert each `32 × 14 × 8 mm` PCB vertically into its keyed tangential pocket with the **IR LED & black photodiode facing UP** toward the disc space and the blue trimpot accessible from underneath:

   | Pod | Track / Signal | Slot Radius & Angle | Bundok 38-Pin ESP32 Target (`J4`) |
   | :--- | :--- | :---: | :--- |
   | **Vane (`Ø82 mm`)** | `D3` (MSB) | `r = 13.0 mm` @ `0°` (`+Y`, North notch) | **`Pin 15 (IO13)`** via `1 kΩ + 10 nF` (`W13`) |
   | **Vane (`Ø82 mm`)** | `D2` | `r = 19.0 mm` @ `90°` (`+X`) | **`Pin 12 (IO14)`** via `1 kΩ + 10 nF` (`W12`) |
   | **Vane (`Ø82 mm`)** | `D1` | `r = 25.0 mm` @ `180°` (`-Y`) | **`Pin 11 (IO27)`** via `1 kΩ + 10 nF` (`W11`) |
   | **Vane (`Ø82 mm`)** | `D0` (LSB) | `r = 31.0 mm` @ `270°` (`-X`) | **`Pin 10 (IO26)`** via `1 kΩ + 10 nF` (`W10`) |
   | **Anemo (`Ø56 mm`)** | `SPD` (8 pulses/rev) | `r = 16.0 mm` @ `0°` (`+Y`) | **`Pin 6 (IO35)`** via `1 kΩ + 10 nF` (`W9`) |

3. **Harness Routing (`J4 WIND 8P`):**
   - Daisy-chain all `5` sensor `VCC` pins together (`+3.3 V` ONLY — never `5 V`!) and all `5` `GND` pins together (`GND Bus`), leaving **`5` individual `DO` wires** (`SPD`, `D0..D3`) = `7` wires total.
   - Route the bundle cleanly along the internal crossbar conduit to the central mast stem (`X = 110 mm`), straight down through the `Ø14 mm` mast bore of `bundok_junction_climate_collar.stl` into the box, and terminate into **`J4 WIND (8P)`**.
4. **Mount Disc Hubs, Top Cover, Couplers & Rotors (Exact Vertical Stack):**
   - Attach the `Ø70 mm` Gray-code disc onto `bundok_vane_gray_disc_hub.stl` (**matte pattern facing DOWN**). Attach the `Ø46 mm` 8-stripe sticker onto `bundok_anemo_speed_disc_hub.stl` (**pattern facing DOWN**).
   - Slide both disc hubs onto the `M3` stainless axles sitting in the lower `3 × 8 × 4 mm` bearings (**both hubs sit strictly below `Z = 19.5 mm`**, holding a **`3.0 mm` optical air gap** above the upward-pointing `TCRT5000` optics). Add a thin `M3` spacer/washer on the shaft only if needed so nothing rubs.
   - Lower `bundok_wind_bar_top.stl` cleanly over both `M3` shafts so its light-tight labyrinth rim encloses both discs and the shafts engage the upper `3 × 8 × 4 mm` bearings.
   - Above the upper bearings, separate the two pieces of `bundok_rotor_axle_couplers.stl` and fasten one onto each `M3` shaft; seat **`bundok_orig_Vane.stl`** (`Ø26 mm` underside cavity) onto the Vane coupler and **`bundok_orig_AnemoFlyersMount.stl`** onto the Anemometer coupler.
   - Press/bond **`bundok_orig_VaneTip_100pct_INFILL.stl`** (`100%` infill counterweight) onto the nose of `bundok_orig_Vane.stl` and verify the vane spins effortlessly without leaning.
   - Press/bond the **`3×` `bundok_orig_AnemoFlyer_cup`** pieces onto the 3 arms of `bundok_orig_AnemoFlyersMount.stl` with all 3 cup openings facing the same rotation direction.
5. **Bolt Wind Crossbar onto Climate Collar:**
   - Seat the crossbar's mast stem onto top of `bundok_junction_climate_collar.stl` and fasten **`4× M3` screws** on the `Ø32 mm` bolt circle.

### Step 4.4 — Tune & Verify Bundok Sensors Before Sealing Service Caps
- **Leave `bundok_pod_service_caps.stl` OFF** until tuning finishes so you can reach all `5` blue `TCRT5000` pots from below:
  1. Rotate each track cleanly over a **black sector** → turn pot until indicator LED just turns **OFF**; rotate onto **white sector** → LED turns cleanly **ON**.
  2. Spin the vane slowly through all `16` compass sectors (`0000 → 1000`): confirm only **one bit changes** at every boundary (`HD = 1`) and align the Vane arrow over `+Y` (North notch on `bundok_wind_bar_top.stl`) at Sector `0` (`0000`) — minor mechanical offset can also be zeroed in firmware via **`Set north`**.
  3. Spin the anemometer under a bright desk lamp / sunlight and confirm `8` clean pulses/rev with zero false triggers on Gray lines.
  4. Snap `bundok_pod_service_caps.stl` into the bottom of both pods (`Ø82 mm` & `Ø56 mm`) and bond `bundok_nameplate.stl` onto the front collar face.

---

## Phase 5 — Node B (Kapatagan): 3D Assembly & Sensor Setup

![Kapatagan Node 3D Assembly & Subsystems](./docs/images/kapatagan_3d_assembly.png)

### Step 5.1 — Drain Collar & Second `BMP280` (`kapatagan_junction_drain_collar.stl`)
1. *(Option A 38-Pin ESP32 Build — skip BMP280 on Option B):* Seat the second **`Bosch BMP280` (`0x76`)** inside the left sun-shaded louvered bay (`X = -86 mm`) of `kapatagan_junction_drain_collar.stl`, feeding its 4 wires through the internal wire port into the box (`J5 BMP280`, **`Pin 33 / IO21 SDA`** + **`Pin 36 / IO22 SCL`** + `+3V3` + `GND`). This gives local `T_local` ultrasonic temperature compensation even when Bundok is off.
2. Check that both front (`+Y`) and offset rear (`-Y`) external drain spouts are completely clear of stringing so rainwater drains freely.

### Step 5.2 — Dry Rear Dual-Proximity Tipping Bucket Assembly
1. **Load `2×` `TCRT5000` Modules into the Dark Baffle Cartridge (`kapatagan_prox_sensor_cartridge.stl`):**
   - Slide **`PROX_RAIN_L`** into the left slot (`X = -8.0 mm`) and **`PROX_RAIN_R`** into the right slot (`X = +8.0 mm`) with IR optics pointing forward (`+Y`) out the two front rectangular apertures beneath the splash drip hood.
   - Feed all wires down the cartridge's enclosed left wire leg into the collar's **`Ø6.4 mm` dry rear conduit bore (`X = -28, Y = -24`)** straight into the box:
     - **Option A (`38-pin ESP32`):** `J4 RAIN PROX` → `+3.3 V`, `GND`, `RAIN_L DO` → `Pin 7 (IO32)`, `RAIN_R DO` → `Pin 8 (IO33)` (each through `1 kΩ` + `10 nF` to `GND`).
     - **Option B (Standalone `ESP32-CAM`):** `+3.3 V`, `GND`, `RAIN_L DO` → `1 kΩ + 10 nF` → **`GPIO13`**, `RAIN_R DO` → `1 kΩ + 10 nF` → **`GPIO14`**.
   - Bolt `kapatagan_prox_sensor_cartridge.stl` flat onto the dry rear shelf of the collar with **`2× M3` screws** at `X = ±26.0 mm`.
2. **Seat Yoke Legs & Matte-White Bucket:**
   - Seat `kapatagan_orig_tipping_bucket_legs.stl` into the **`100.4 × 33.4 mm` `legs_cradle`** pocket in the center of the collar deck.
   - Place `kapatagan_tipping_bucket_prox_MATTE_WHITE.stl` between the yoke legs so its **`11 × 18 mm` matte-white rear flag faces `-Y`** toward the sensor cartridge apertures (`~3.3 mm` optical gap) and slide the **`M3` stainless axle** through.
   - Rock the seesaw gently by hand: it must pivot smoothly between **`-6.0°`** and **`+6.0°`** with zero binding or scraping against the collar.
3. **Tune Both Rain Proximity Trimpots BEFORE Fitting the Sleeve:**
   - Power the `3.3 V` sensor rail and slowly turn each blue pot while rocking the bucket by hand until:
     - **Bucket Resting Left (`-6°`):** Left LED **ON** (`L = 1`), Right LED **OFF** (`R = 0`) → `LEFT`
     - **Bucket Held Balanced (`0°`):** Both LEDs **OFF** (`L = 0, R = 0`) → `MID`
     - **Bucket Resting Right (`+6°`):** Left LED **OFF** (`L = 0`), Right LED **ON** (`R = 1`) → `RIGHT`
   - Never leave pots adjusted where both LEDs stay **ON** simultaneously `(1, 1)`. Once verified, dab a bead of silicone around the wire bundle inside the `X = -28, Y = -24` dry conduit bore so no spray enters the box.

### Step 5.3 — Glazed Sleeve, Funnel & Debris Screen
1. Push `kapatagan_enclosure_sleeve_window.stl` firmly down into the **`140.6 × 73.4 mm` perimeter groove** around the collar deck so its front acrylic window faces forward (`+Y`) over the tipping bucket and its rear clears the sensor cartridge.
2. Seat `kapatagan_orig_funnel.stl` (`140 × 72.8 mm`, **`82.17 cm²`** catch mouth) flush onto the top rim of the sleeve.
3. Drop `kapatagan_funnel_debris_screen.stl` into the funnel throat and bond `kapatagan_nameplate.stl` onto the front bezel.

### Step 5.4 — Ilog River Column (`AJ-SR04M / JSN-SR04T`) & Eye `ESP32-CAM` Dock
1. **Attach Dock & Prepare `Ø75 mm` Tube:**
   - Clip/bolt `kapatagan_river_eye_dock.stl` onto the right bottom edge (`X = +79 mm`) of Kapatagan's `158 × 90 × 60 mm` junction box.
   - Apply a waterproof **`cm` scale strip** down the outside of the **`Ø75 mm × 450 mm`** clear tube facing forward-right toward the camera pedestal (`-Y`), drill an **`18 cm` height overflow safety hole** (so water can never enter the `20–25 cm` ultrasonic blind zone), align any optional bottom drain tap with the dock's front notch, and seat the tube firmly into the `Ø75.6 mm` socket.
2. **Install `AJ-SR04M / JSN-SR04T` Ultrasonic Head (`kapatagan_ilog_ultrasonic_cap.stl`):**
   - Push the **`Ø22 mm` waterproof transducer** downward into the `Ø22.4 mm` central bore of `kapatagan_ilog_ultrasonic_cap.stl` until flush.
   - Route its shielded coax cable out the `6 mm` side slot and cleanly into the Kapatagan junction box to its small driver PCB inside the tray's right-front bay (**verify `R19` pad on `AJ-SR04M` is empty / open** for standard Mode 0 `TRIG/ECHO` operation).
   - Seat the ultrasonic cap straight onto the top of the `Ø75 mm` clear tube.
3. **Install `AI-Thinker ESP32-CAM` (`kapatagan_eye_cam_pod.stl`):**
   - **Flash the `ESP32-CAM` sketch FIRST** (using `ESP32-CAM-MB` or FTDI before boxing it up!).
   - Slide the flashed `ESP32-CAM` board into `kapatagan_eye_cam_pod.stl` so the **`OV2640` lens centers inside the `Ø9.6 mm` front cutout** and the blinding onboard Flash LED stays blocked inside the opaque dark housing.
   - Press the pod's bottom `Ø6.0 mm` post into the pedestal hole (`Y = -150 mm`) on `kapatagan_river_eye_dock.stl` and aim strictly at the `cm` scale strip on the clear river tube (**privacy check: aimed only at the scale tube, never at walkways/visitors**).

### Step 5.5 — Kapatagan Electronics Wiring: Choose Option A or Option B

![Option A: 38-Pin ESP32 + 2-Wire Switched ESP32-CAM](./docs/images/perfboard/rain_cam_option_a_38pin.png)

![Option B: Standalone Single ESP32-CAM + Rain Prox + AJ-SR04M](./docs/images/perfboard/rain_cam_option_b_standalone.png)

| Build Option | Sketches to Flash | Sensors Active | Critical Wiring Highlights |
| :--- | :--- | :--- | :--- |
| **Option A *(Recommended Full Build)*:** `38-pin ESP32` Perfboard + Switched `ESP32-CAM` | `kapatagan_main_38pin.ino` + `kapatagan_eye_cam.ino` | `2×` Rain Prox (`IO32/33`) + **`BMP280`** (`IO21/22`) + **`AJ-SR04M / JSN-SR04T`** (`IO17/18`) + `VBAT` (`IO36`) + **0 mA Switched `ESP32-CAM`** | Follow `W1..W9` on [`final_all_2_green_pcbs.png`](./docs/images/perfboard/final_all_2_green_pcbs.png). Connect **`ONLY 2 WIRES` (`SW_5V`, `GND`)** from `J7` (`470 µF` cap!) to `ESP32-CAM`. Put `10 kΩ / 18 kΩ` divider on `ECHO → Pin 30 (IO18)`. |
| **Option B *(Bench Fallback — 1 MCU Only)*:** Standalone `AI-Thinker ESP32-CAM` | `standalone_cam_rain_demo.ino` | `2×` Rain Prox (`IO13/14`) + **`AJ-SR04M` Ultrasonic** (`IO15/12`) + `OV2640` Camera *(no `BMP280` or `VBAT`)* | **Keep microSD slot EMPTY!** Power TCRT5000s at `3.3 V`. **Mandatory `10 kΩ / 18 kΩ` divider on `ECHO → GPIO12`** (`≤ 3.21 V` AND keeps `GPIO12 LOW` at boot!). Place `470 µF 10 V + 100 nF` across `5 V / GND`. |

---

## Phase 6 — Flashing, Calibration & Final Bench Verification

![Final Combined Printable Map for Both Green Perfboards](./docs/images/perfboard/final_all_2_green_pcbs.png)

1. **Flash Firmware (`Arduino IDE 2.x`, Zero External Libraries Needed):**
   - **38-Pin `ESP32` (`kapatagan_main_38pin.ino`):** Board = **`ESP32 Dev Module`**, Upload Speed = `921600` (or `115200`), Serial Monitor = `115200`.
   - **AI-Thinker `ESP32-CAM` (`kapatagan_eye_cam.ino` or `standalone_cam_rain_demo.ino`):** Board = **`AI Thinker ESP32-CAM`**, PSRAM = **`Enabled`**, Partition Scheme = **`Huge APP (3MB No OTA/1MB SPIFFS)`**. If flashing via FTDI, temporarily jumper `IO0 ↔ GND` during upload, then remove the jumper and press `RST`.
2. **Connect to Live Dashboard:**
   - On your phone/laptop, join Wi-Fi **`BatanganGrid-Demo`** (password: **`batangan2026`**) and browse to **`http://192.168.4.1`**.
3. **Check Dual-Proximity Rain Polarity:**
   - Open Serial Monitor (`115200 baud`). At `-6°` Left rest it must print `[STAT] L=1 R=0`; at level `0°`, `0 | 0`; at `+6°` Right rest, `L=0 R=1`. If inverted, set `PROX_ACTIVE_LOW = false;` in the sketch and re-upload.
   - Perform **`100` alternating hand tips**: confirm **`100` counted tips, `0` bounces, `0` misses**.
   - Slowly drip **`50 mL`** of water into the `82.17 cm²` funnel: expect **`~30 tips` (`~6.08 mm`)**, reaching Yellow/Orange+ band and auto-triggering a fresh snapshot.
4. **Calibrate Ilog River Tube (`AJ-SR04M / JSN-SR04T`):**
   - Keep the ultrasonic transducer **`≥ 20 cm`** above water surface (pings closer than `20 cm` safely report `NO READING` rather than bogus zeros).
   - Verify `≤ 1 cm` reading jitter across `3` static water heights for `60 s`, click **`Zero River`**, then pour **`250 mL`** into the `Ø75 mm` tube (`≈ 5.7 cm` level jump). Combined with `50 mL` rain, confirm **`FLOOD WATCH`** triggers a clean `OV2640` JPEG upload in `< 10 s` with zero brown-out resets.
5. **Verify Bundok Node & Dual-`BMP280` Sync:**
   - Confirm both `BMP280` chips report Chip ID **`0x58`** and stay within `|ΔP| ≤ 1.0 hPa` side by side.
   - Spin Bundok under a 3-speed fan (`v = a + b·f`), check all `16` compass sectors + `Set north`, cover `BH1750` (`0x23`), check `|T_BMP280 - T_DHT22| ≤ 1.5 °C`, test `MQ135` (`≥ 10 min` preheat) with an alcohol swab held `10 cm` from its isolated left pod, and verify `Kuryente` `12 V AC` pot & outage toggle.
6. **Final Weather Sealing & `10-Minute` Splash Test:**
   - Re-verify all TPU gaskets, silicone seals around wire conduits, and acrylic window adhesion.
   - Fasten the `4` corner lid screws on both boxes, snap in the `8×` **`corner_screw_plugs_x4`** caps, and perform a **`10-minute` shower/spray test** before opening boxes to confirm both electronics bays and the rear tipping-bucket cartridge remain bone dry.
