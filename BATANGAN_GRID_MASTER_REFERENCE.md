# BATANGAN GRID · VERSION 3 MASTER ENGINEERING REFERENCE

> **Six Sensor Heads on Two Unified ESP32-S3 Nodes · Dual Bosch BMP280 · 100% IR Proximity Sensing · Seamless `158 × 90 × 60 mm` Waterproof Enclosure System · Halo-Free Industrial Architecture**

**Revision:** `v3.0` (`2026-12-03`) · **Supersedes:** [`Batangan_Grid_Two-Node_Build_Plan_v2 (1).docx`](./Batangan_Grid_Two-Node_Build_Plan_v2%20%281%29.docx) · **License & Attribution:** Hardware & CAD derivatives follow **CC BY 4.0** (crediting *Weather Station One, Part 5, by Harry*).

---

## Executive Summary & Version 2 → Version 3 Architecture Delta

![Batangan Grid v3.0 — Photorealistic Two-Node Prototype Studio Render](./docs/images/batangan_grid_duo_hero.png)

**Batangan Grid v3.0** unifies six environmental and infrastructure sensing heads—**Bundok** (wind, barometric pressure, lux), **Baybay** (coast humidity, temperature, relative air index), **Kuryente** (low-voltage AC bench rig), **Kapatagan** (tipping-bucket rainfall + barometric pressure), **Ilog** (river column ultrasonic level & rise rate), and **Eye** (event-triggered snapshot camera)—across two cohesive ESP32-S3 nodes anchored directly onto the user's owned **`158 × 90 × 60 mm` IP65 ABS waterproof plastic junction boxes**.

> [!IMPORTANT]
> **What Changed in Version 3.0 (Clean, Rugged, Intentional Engineering)**
> 1. **Existing `158 × 90 × 60 mm` IP65 Junction Box Integration**: Both nodes lock seamlessly onto the `158.0 × 90.0 × 60.0 mm` (`R = 6.0 mm`) waterproof project boxes via a shared **`10 mm` stepped wrap-around collar skirt** (`0.4 mm` slip clearance), an intentional **`2.0 mm` exposed black TPU perimeter shadow-gap gasket**, four **flush snap-in corner screw cover plugs**, and a drop-in internal electronics sled (`144 × 76 mm`).
> 2. **NO LED Halo Ring (Halo-Free Industrial Build)**: The v2 16-LED SK6812 Halo PCB, natural-PETG diffuser band, `SW_HALO` load switch, `SN74AHCT1G125` level shifter, and 30 Hz LED animation loop are **permanently removed**. Both boards keep only a single minimal onboard green `STATUS_LED` (`GPIO21`) for heartbeat/bring-up. All live states, rule alerts, and warnings render clearly on the **`BatanganGrid-Demo` Wi-Fi Dashboard**, lowering BoM cost, mechanical height, and battery draw.
> 3. **Dual Bosch BMP280 Network (Both Nodes)**: Obsolete BMP180 is replaced by **Bosch BMP280** (`I²C 0x76 / 0x77`, Chip ID `0x58`) on **both Bundok and Kapatagan**, housed inside dedicated sun-shaded external louvered climate bays. Enables cross-node barometric differential (`ΔP`), multi-node barometer drift checking, and autonomous local ultrasonic speed-of-sound compensation (`c(T)`) on Kapatagan even when Bundok is offline.
> 4. **100% Proximity-Only Mechanical Sensing (`7×` Unified Modules)**: All glass/plastic reed switches, bucket magnets, and AS5600 rotary chips are eliminated. One standardized IR reflective proximity sensor module (**TCRT5000 / HW-201 / FC-51 LM393**, `32 × 14 × 8 mm`) handles all 7 positions: **4×** staggered Gray-code wind direction, **1×** 8-stripe anemometer speed, and **2×** dry rear tipping-bucket state detection `(1,0) ↔ (0,1)`.
> 5. **Two Tailored Sub-100mm 4-Layer PCBs**: Custom manufacturing-ready KiCad 8 boards (`98.0 × 68.0 mm`) with identical footprints, mounting holes, power trees, and unified GPIO numbering so one firmware image runs both nodes.
> 6. **Measured Real Funnel Catch Area Correction**: Direct CAD analysis of [`tipping bucket_funnel.stl`](./TIPPING%20BUCKET/tipping%20bucket_funnel.stl) confirms it is a **`140.0 × 72.8 mm` rounded rectangle** (top inner catch mouth `128.8 × 66.6 mm`, `R = 20.5 mm`, exact catch area **`82.17 cm²`**), not a `Ø100 mm` circle (`78.54 cm²`). All rain calibration math in v3.0 uses **`82.17 cm²`** (`1 mm = 8.22 mL`, `0.2 mm tip = 1.64 mL`).

---

## Table of Contents & Quick Navigation

| Section | Focus | Key Artifacts |
| :--- | :--- | :--- |
| [§1 System Architecture](#1-system-architecture--product-family-design) | Dual-node topology, `158×90×60` design language, link architecture | [`system_architecture_v3.png`](./docs/images/system_architecture_v3.png) |
| [§2 Complete Bill of Materials](#2-complete-bill-of-materials-bom) | Shared core, sensors, fasteners, filaments, proposal cost bands | [`bundok_bom.csv`](./pcb/bundok_mainboard/manufacturing/bundok_mainboard_bom.csv) · [`kapatagan_bom.csv`](./pcb/kapatagan_mainboard/manufacturing/kapatagan_mainboard_bom.csv) |
| [§3 Dual-Node PCB Engineering](#3-dual-node-pcb-engineering-reference) | 4-layer schematics, routing stats, unified GPIO map, power tree, DRC | [`pcb/bundok_mainboard/`](./pcb/bundok_mainboard/) · [`pcb/kapatagan_mainboard/`](./pcb/kapatagan_mainboard/) |
| [§4 Proximity-Only 3D CAD](#4-proximity-only-mechanical-sensing--3d-remodeling) | Wind pods, dry dual-prox bucket, `158×90×60` cutaway, print matrix | [`cad/`](./cad/) · [`bundok_complete_assembly.3mf`](./cad/bundok_3d/bundok_complete_assembly.3mf) · [`kapatagan_complete_assembly.3mf`](./cad/kapatagan_3d/kapatagan_complete_assembly.3mf) |
| [§5 Dual BMP280 Subsystem](#5-dual-bmp280-barometric--environmental-subsystem) | Cross-node `ΔP`, Chip ID `0x58`, local `c(T)` compensation | [`junction_box_integration.png`](./docs/images/junction_box_integration.png) |
| [§6 Coast, Power, River & Eye](#6-coast-baybay-power-kuryente-river-ilog--eye-subsystems) | Baybay MQ135 isolation, Kuryente low-voltage safety, Ilog column, ESP32-CAM | [`kapatagan_3d_assembly.png`](./docs/images/kapatagan_3d_assembly.png) |
| [§7 Firmware, Telemetry & Rules](#7-unified-firmware-esp-now-packet--link-rules) | 48-byte packet, adaptive baselines, 4 link rules, Wi-Fi dashboard, Eco mode | [`system_architecture_v3.png`](./docs/images/system_architecture_v3.png) |
| [§8 Calibration & Test Plan](#8-complete-calibration--validation-test-matrix) | Bench stimuli, 720-step Gray check, 100-tip zero-bounce check, splash test | [`verify_pcbs.py`](./scripts/verify_pcbs.py) · [`verify_3d_models.py`](./scripts/verify_3d_models.py) |
| [§9 Build Gates & Showcase](#9-build-gates-7-beat-showcase-runbook--stage-kit) | 5 phases (12 weeks), 7-beat live demo script, stage kit, rehearsal rules | [`Batangan_Grid_Two-Node_Build_Plan_v2 (1).docx`](./Batangan_Grid_Two-Node_Build_Plan_v2%20%281%29.docx) |
| [§10 Risks, Checks & License](#10-risk-register-open-bench-checks--cc-by-40-attribution) | Failure modes, mitigations, open field checks, CC BY 4.0 credit | [`61764-...pdf`](./weather-station-one-part-5-the-wind-vane-and-anemometer-model_files/61764-weather-station-one-part-5-the-wind-vane-and-anemometer-7adc624b-ccd9-42fc-90b6-40cd51764731.pdf) |

---

## Repository & Deliverable File Map

<details>
<summary><strong>Expand Complete Generated & Reference Directory Tree (All Clickable Paths)</strong></summary>

```text
EMBEDDED/
├── BATANGAN_GRID_MASTER_REFERENCE.md         <-- THIS MAIN REFERENCE
├── ASSEMBLY_AND_SENSOR_SETUP_GUIDE.md        <-- STEP-BY-STEP 3D PARTS & SENSOR SETUP GUIDE
├── PERFBOARD_WIRING_GUIDE.md                 <-- VISUAL PERFBOARD ("NO CUSTOM PCB") BUILD GUIDE
├── Batangan_Grid_Two-Node_Build_Plan_v2 (1).docx   (Preserved v2 baseline)
├── TIPPING BUCKET/                           (Preserved original rain gauge STLs/3MF)
├── weather-station-one-part-5-.../           (Preserved Weather Station One Part 5 STLs/PDF)
│
├── pcb/
│   ├── bundok_mainboard/
│   │   ├── bundok_mainboard.kicad_pro / .kicad_sch / .kicad_pcb
│   │   ├── manufacturing/ (bundok_mainboard_gerbers.zip, *_bom.csv, *_cpl.csv, 9 Gerbers, .drl)
│   │   └── renders/ (bundok_mainboard_pcb.png/.svg, bundok_mainboard_schematic.png/.svg)
│   └── kapatagan_mainboard/
│       ├── kapatagan_mainboard.kicad_pro / .kicad_sch / .kicad_pcb
│       ├── manufacturing/ (kapatagan_mainboard_gerbers.zip, *_bom.csv, *_cpl.csv, 9 Gerbers, .drl)
│       └── renders/ (kapatagan_mainboard_pcb.png/.svg, kapatagan_mainboard_schematic.png/.svg)
│
├── 3D_PRINT_READY/                           (Ready-to-slice pack: 33 STLs w/ duplicates + 4 templates)
│   ├── PRINT_CHECKLIST.md                    (Complete print checklist, slicer profiles & L×W×H dimensions)
│   ├── 01_WHITE_PETG_OR_ASA_STRUCTURAL/      (23 structural STLs incl. 2× trays, 2× screw plates, 3× cups)
│   ├── 02_WHITE_100PCT_INFILL_BALANCE/       (1 STL: VaneTip counterweight at 100% infill)
│   ├── 03_BLACK_TPU_95A_GASKETS/             (2 STLs: 2× IP65 junction box lid perimeter gaskets)
│   ├── 04_DARK_OR_ACCENT_PETG_PARTS/         (6 STLs: proximity cartridge, cam pod, screen, panel, plates)
│   └── 05_OPTICAL_DISC_2COLOR_SWAP/          (1 STL: 2-color disc M600 @ 0.8mm + printable 1:1 templates)
├── cad/
│   ├── batangan_grid_v3_studio.blend         (Self-contained Blender 4.5.3 LTS scene w/ 6 cameras)
│   ├── shared_3d/
│   │   ├── junction_box_158x90x60_ref.stl    (Reference envelope only — DO NOT PRINT)
│   │   ├── internal_electronics_tray.stl     (Drop-in PCB + 18650 + breakout sled)
│   │   ├── junction_box_lid_gasket_tpu.stl   (2.0 mm exposed black TPU weather-seal seam)
│   │   └── corner_screw_plugs_x4.stl         (4× flush snap-in corner screw plugs)
│   ├── kapatagan_3d/
│   │   ├── kapatagan_complete_assembly.3mf   (Full color-coded CAD assembly)
│   │   ├── kapatagan_junction_drain_collar.stl
│   │   ├── kapatagan_tipping_bucket_prox.stl
│   │   ├── kapatagan_prox_sensor_cartridge.stl
│   │   ├── kapatagan_enclosure_sleeve_window.stl
│   │   ├── kapatagan_funnel_debris_screen.stl
│   │   ├── kapatagan_river_eye_dock.stl
│   │   ├── kapatagan_ilog_ultrasonic_cap.stl
│   │   ├── kapatagan_eye_cam_pod.stl
│   │   └── kapatagan_nameplate.stl
│   ├── bundok_3d/
│   │   ├── bundok_complete_assembly.3mf      (Full color-coded CAD assembly)
│   │   ├── bundok_junction_climate_collar.stl
│   │   ├── bundok_kuryente_side_panel.stl
│   │   ├── bundok_wind_bar_bottom.stl
│   │   ├── bundok_wind_bar_top.stl
│   │   ├── bundok_vane_gray_disc_hub.stl
│   │   ├── bundok_rotor_axle_couplers.stl
│   │   ├── bundok_gray_code_disc_2color.stl
│   │   ├── bundok_anemo_speed_disc_hub.stl
│   │   ├── bundok_pod_service_caps.stl
│   │   └── bundok_nameplate.stl
│   └── optical_templates/
│       ├── gray_code_disc_1to1.svg / .png    (300 DPI exact 1:1 staggered Gray disc + protractor)
│       └── anemo_8stripe_disc_1to1.svg / .png (300 DPI exact 1:1 8-stripe speed disc)
│
├── dashboard/                                (Batangas City Digital Twin, ST-GNN Deep Learning & 3D Studio)
│   ├── public/models/                        (bundok_node_v3.glb & kapatagan_node_v3.glb w/ animation pivots)
│   └── src/                                  (React + TypeScript + Three.js + Tailwind civic command center)
│
├── docs/images/
│   ├── perfboard/                            (5 visual 38-pin ESP32 7×9 cm perfboard build diagrams)
│   ├── batangan_grid_duo_hero.png
│   ├── whole_setup_gallery.png
│   ├── whole_setup_collar_closeup.png
│   ├── whole_setup_rear_34.png / whole_setup_top_overview.png
│   ├── whole_setup_low_hero.png / whole_setup_side_profile.png
│   ├── system_architecture_v3.png
│   ├── bundok_3d_assembly.png
│   ├── kapatagan_3d_assembly.png
│   ├── proximity_sensing_detail.png
│   └── junction_box_integration.png
│
└── scripts/
    ├── generate_pcbs.py / verify_pcbs.py
    ├── generate_3d_models.py / verify_3d_models.py
    ├── generate_diagrams.py
    ├── render_blender_studio.py / render_3d_studio.py
    ├── build_studio_blend_and_gallery.py / run_whole_setup_renders.py
    ├── compile_3d_print_pack.py
    ├── export_web_glb_models.py
    └── generate_perfboard_diagrams.py
```

</details>

---

## 1. System Architecture & Product-Family Design

![Batangan Grid v3.0 System Architecture](./docs/images/system_architecture_v3.png)

### Product-Family Design Goals
1. **Two Housings, Nothing Loose**: Every sensor module, cell, and circuit board lives cleanly inside or seamlessly attached to the two existing **`158 × 90 × 60 mm`** waterproof project junction boxes. The only external bench cords are Kapatagan's USB-C hub supply and Bundok's low-voltage `12 V AC` stimulus rig lead.
2. **Cohesive Industrial Silhouette**: Both nodes share identical bottom-to-collar proportions: a matte charcoal/grey `158 × 90 × 60 mm` ABS box base, an intentional **`2.0 mm` exposed black TPU shadow-gap seal** at `Z = 60..62 mm`, a `10 mm` stepped white PETG/ASA overlap collar with flush corner screw plugs, and crisp blue/slate accent panels.
3. **Zero Fragile Mechanical Contacts**: Wind speed, wind direction, and rainfall tips all use one identical, shock-immune **TCRT5000 / HW-201 IR reflective proximity module** (`7` units total across both nodes).
4. **Resilient Dual-Barometer Sensing**: Placing a **Bosch BMP280** on both nodes enables cross-node pressure delta (`ΔP`), automatic sensor drift checking, and temperature-compensated river ultrasonic measurement even during radio blackouts.

```mermaid
flowchart LR
    subgraph BUNDOK["BUNDOK NODE · 158×90×60 IP65 Box (Battery / Solar / USB-C)"]
        direction TB
        B_WIND["Bundok Head<br/>4× TCRT5000 Gray-Code Vane<br/>1× TCRT5000 8-Stripe Anemo<br/>BMP280 (0x76) + BH1750 (0x23)"]
        B_COAST["Baybay Head<br/>DHT22 (GPIO16) + MQ135 (GPIO7)<br/>Thermally Isolated Wing Pod"]
        B_PWR["Kuryente Head<br/>ZMPT101B (GPIO6)<br/>12V AC Low-Voltage Rig"]
        B_MCU["Bundok 4-Layer PCB<br/>ESP32-S3-MINI-1-N8"]
        B_WIND & B_COAST & B_PWR --> B_MCU
    end

    subgraph KAPATAGAN["KAPATAGAN NODE · 158×90×60 IP65 Box (USB-C Hub + 18650 Backup)"]
        direction TB
        K_RAIN["Kapatagan Head<br/>2× TCRT5000 Dry Rear Bucket<br/>82.17 cm² Funnel (~0.2 mm/tip)<br/>BMP280 (0x76)"]
        K_RIVER["Ilog Head<br/>JSN-SR04T Ultrasonic (Ø75 Tube)<br/>Local BMP280 c(T) Compensation"]
        K_EYE["Eye Add-On<br/>ESP32-CAM OV2640 (Switched 5V)<br/>470 µF Bulk Anti-Brownout"]
        K_MCU["Kapatagan 4-Layer PCB<br/>ESP32-S3-MINI-1-N8 + Wi-Fi AP"]
        K_RAIN & K_RIVER & K_EYE --> K_MCU
    end

    B_MCU -- "ESP-NOW (1 Hz Live / 60 s Eco)<br/>48-Byte Binary Packet" --> K_MCU
    K_MCU -- "4 Link Rules + 6 Live Tiles<br/>Local HTTP / WebSocket" --> DASH["Phone / Laptop Dashboard<br/>SSID: BatanganGrid-Demo<br/>(QR Access · No Internet)"]
```

### Node Split & Module Mapping

| Head (Node) | Sensors (v3.0) | Primary Measurements | Bench Stage Stimulus | Proposal Cost Band (Pre-Housing) |
| :--- | :--- | :--- | :--- | :--- |
| **Bundok** *(Bundok)* | `5×` TCRT5000 IR Proximity, **BMP280**, BH1750 | Wind speed, 3 s gust, 16-pt direction, pressure, temp, lux | 3-speed fan; hand over BH1750 window | \$30–45 |
| **Baybay** *(Bundok)* | DHT22 (AM2302), MQ135 | Relative humidity, temp, relative air index | Covered cup of warm water; alcohol swab | \$18–30 *(predates MQ135)* |
| **Kuryente** *(Bundok)* | ZMPT101B on 12 V AC bench adapter | RMS voltage, 60 Hz frequency, outage flag | `10 kΩ` voltage pot & outage toggle switch | \$15–25 |
| **Kapatagan** *(Kapatagan)* | Remodeled tipping bucket + `2×` TCRT5000, **BMP280** | Rainfall (mm), rain rate (mm/h), pressure, local temp | Measured `50 mL` steady pour (`≈ 6.08 mm`) | \$25–40 |
| **Ilog** *(Kapatagan)* | JSN-SR04T waterproof ultrasonic, Ø75 mm clear tube | River level (cm), 30 s rise rate (cm/min) | Measured `250 mL` pour (`≈ 5.7 cm` rise) | \$25–40 |
| **Eye** *(Kapatagan)* | AI-Thinker ESP32-CAM (OV2640) | Event-triggered SVGA JPEG snapshot | Rule fire or Dashboard `Snapshot` button | +\$8–12 |

---

## 2. Complete Bill of Materials (BOM)

Two tailored 4-layer PCBs, one shared MCU module (`ESP32-S3-MINI-1-N8`), one protected 18650 Li-ion cell type, and seven identical TCRT5000 proximity modules cover both nodes. Full component-level SMD/THT assembly BOMs with LCSC part numbers and pick-and-place centroid tables are exported at:
- **Bundok:** [`bundok_mainboard_bom.csv`](./pcb/bundok_mainboard/manufacturing/bundok_mainboard_bom.csv) · [`bundok_mainboard_cpl.csv`](./pcb/bundok_mainboard/manufacturing/bundok_mainboard_cpl.csv)
- **Kapatagan:** [`kapatagan_mainboard_bom.csv`](./pcb/kapatagan_mainboard/manufacturing/kapatagan_mainboard_bom.csv) · [`kapatagan_mainboard_cpl.csv`](./pcb/kapatagan_mainboard/manufacturing/kapatagan_mainboard_cpl.csv)

| Subsystem | Part / Specification | Bundok Qty | Kapatagan Qty | Engineering Notes |
| :--- | :--- | :---: | :---: | :--- |
| **Enclosure** | `158 × 90 × 60 mm` IP65 ABS Waterproof Junction Box | 1 | 1 | **Already owned.** `R=6 mm` corners; 4× corner M4 screws at `146×78 mm`. |
| **Core PCB** | Custom 4-Layer PCB (`98.0 × 68.0 mm`, 1.6 mm ENIG/HASL) | 1 | 1 | Tailored per node (`bundok_mainboard` / `kapatagan_mainboard`), identical GPIO map. |
| **MCU** | Espressif `ESP32-S3-MINI-1-N8` (8 MB Flash, PCB Ant) | 1 | 1 | Native USB (`GPIO19/20`), zero USB-UART bridge IC needed. |
| **Power Path** | `BQ24074RGTR` + `TPS63802DLAR` (3.3V) + `TPS61023DRLR` (5V) | 1 set | 1 set | On-board SMD; USB-C + Solar (`SS34` + `SMBJ6.0A`) + 3× `TPS22918` load switches. |
| **Battery** | Protected `18650` Li-ion Cell (`3000 mAh`, JST-PH 2-pin) | 1 | 1 | Protected pack or cell holder; fits beside PCB on internal tray. |
| **Solar** | `5 V` `1 W` Solar Panel w/ JST-PH Lead | 1 | Optional | Clamped & reverse-blocked on `J3`. |
| **Barometer** | **Bosch `BMP280` Breakout (`I²C 0x76`)** | **1** | **1** | **Present on BOTH nodes** in external louvered bays; verify Chip ID `0x58`. |
| **Proximity** | **TCRT5000 / HW-201 / FC-51 LM393 IR Module (`32×14×8 mm`)** | **5** | **2** | **100% standardized (`7` total).** Active 3.3 V switched via `U6` (`SW_PROX`). |
| **Wind Mech** | `3 × 8 × 4 mm` Miniature Steel Bearings + `M3` Stainless Axles | 4 brg / 2 ax | — | Press-fit into remodeled `bundok_wind_bar_top/bottom`. |
| **Climate / Lux** | `BH1750` Light (`0x23`) + `DHT22` (`AM2302`) + `MQ135` | 1 ea | — | BH1750 under window; DHT22 w/ BMP280 in louvers; MQ135 thermally isolated. |
| **Power Head** | `ZMPT101B` Module + Sealed `12 V AC` Adapter + `10 kΩ` Pot + Toggle | 1 set | — | **LOW VOLTAGE ONLY** (`12 V AC`); never connect mains to printed bench rig. |
| **River & Eye** | `JSN-SR04T` Ultrasonic + Ø75 mm Clear Tube (`450 mm`) + `ESP32-CAM` | — | 1 set | Includes `470 µF 10 V` bulk cap on PCB `C_BULK`; flash camera via `ESP32-CAM-MB`. |
| **Hardware** | `M3` Brass Heat-Set Inserts, `M3×10` Screws, `2 mm` Acrylic Window | 1 set | 1 set | Acrylic `78 × 46 × 2 mm` glued inside Kapatagan viewing sleeve rebate. |
| **Filaments** | White PETG or ASA (bodies), Matte Black PETG/PLA (optical), Black TPU (gaskets) | Shared | Shared | ASA recommended for long-term UV outdoors; PETG works cleanly for showcase. |

---

## 3. Dual-Node PCB Engineering Reference

> [!TIP]
> **Building Without Custom PCBs (38-Pin ESP32 Perfboard Option):** If you are hand-wiring both nodes on standard **`7 × 9 cm` perfboards** ("boards with just holes") + **38-pin `ESP32-WROOM-32` (`19 × 2` pins)** sockets instead of ordering the 4-layer KiCad boards below, follow the illustrated [`PERFBOARD_WIRING_GUIDE.md`](./PERFBOARD_WIRING_GUIDE.md) (`ADC1`-only analog pins `VP/VN/IO34`, hardware `I²C` `IO21/22`, flash pins `6–11` & strap `IO12` untouched, drops inside [`internal_electronics_tray.stl`](./cad/shared_3d/internal_electronics_tray.stl)).

Both boards share an identical **`98.0 × 68.0 mm`** rounded-rectangle outline (`R = 3.0 mm`, under the economical `100 × 100 mm` fabrication tier), four **`Ø3.2 mm` M3 mounting holes** at `(5, 5)`, `(93, 5)`, `(5, 63)`, `(93, 63)`, a strict **`16.0 × 10.0 mm` 4-layer copper keepout** (`X = 41..57, Y = 0..10 mm`) under the `ESP32-S3-MINI-1-N8` antenna, and an identical left-edge USB-C + solar/battery power block.

### 3.1 Bundok Mainboard (`pcb/bundok_mainboard/`)
> **Verified Stats:** `87` components · `477` routed trace segments · `188` vias · `0` unrouted nets · `≥0.18 mm` clearance · 4-Layer RS-274X Gerbers ready: [`bundok_mainboard_gerbers.zip`](./pcb/bundok_mainboard/manufacturing/bundok_mainboard_gerbers.zip)

![Bundok Mainboard 4-Layer PCB Render](./pcb/bundok_mainboard/renders/bundok_mainboard_pcb.png)
![Bundok Mainboard Schematic Architecture](./pcb/bundok_mainboard/renders/bundok_mainboard_schematic.png)

### 3.2 Kapatagan Mainboard (`pcb/kapatagan_mainboard/`)
> **Verified Stats:** `76` components · `388` routed trace segments · `154` vias · `0` unrouted nets · `≥0.18 mm` clearance · Includes `470 µF 10 V` bulk cap at `J7` · 4-Layer RS-274X Gerbers ready: [`kapatagan_mainboard_gerbers.zip`](./pcb/kapatagan_mainboard/manufacturing/kapatagan_mainboard_gerbers.zip)

![Kapatagan Mainboard 4-Layer PCB Render](./pcb/kapatagan_mainboard/renders/kapatagan_mainboard_pcb.png)
![Kapatagan Mainboard Schematic Architecture](./pcb/kapatagan_mainboard/renders/kapatagan_mainboard_schematic.png)

### 3.3 Unified ESP32-S3-MINI-1 GPIO Allocation Table

One compiled firmware binary runs both boards seamlessly using a persistent NVS node-role flag (`ROLE_BUNDOK` / `ROLE_KAPATAGAN`), because non-conflicting peripherals sit on dedicated unified pins:

| GPIO | Shared / Node Function | Bundok Assignment | Kapatagan Assignment | Electrical Conditioning & Reset State |
| :---: | :--- | :--- | :--- | :--- |
| **`0`** | Strapping / User Button | `SW1` Boot/User (`Set north`) | `SW1` Boot/User (`Zero river` / `DEMO`) | `10 kΩ` pull-up to `+3V3`; clean at reset |
| **`1`** | Battery Sense (`ADC1`) | `VBAT` `100k / 100k` divider + `100 nF` | `VBAT` `100k / 100k` divider + `100 nF` | ADC1 active alongside Wi-Fi |
| **`2`** | Wind Speed Pulse (`PCNT`) | `PROX_WIND_SPD` (`J4.3`) | Unused (`NC`) | `1 kΩ` + `10 nF` RC glitch filter |
| **`4`** | Tipping Bucket Left (`RTC`) | Unused (`NC`) | `PROX_RAIN_L` (`J4.3`) | `1 kΩ` + `10 nF` RC filter; RTC wakeup capable |
| **`5`** | Tipping Bucket Right (`RTC`) | Unused (`NC`) | `PROX_RAIN_R` (`J4.4`) | `1 kΩ` + `10 nF` RC filter; RTC wakeup capable |
| **`6`** | Analog Ch 1 (`ADC1`) | `ZMPT_ADC` (`J9.3`) | Unused (`NC`) | `10 kΩ / 15 kΩ` divider + `10 nF` + `BAT54S` clamp |
| **`7`** | Analog Ch 2 (`ADC1`) | `MQ135_ADC` (`J8.3`) | Unused (`NC`) | `10 kΩ / 15 kΩ` divider + `100 nF` + `BAT54S` clamp |
| **`8`** | I²C `SDA` *(Both Nodes)* | **BMP280 (`J5`) + BH1750 (`J6`)** | **BMP280 (`J5`) + Aux (`J8`)** | Shared `4.7 kΩ` pull-up to `+3V3` |
| **`9`** | I²C `SCL` *(Both Nodes)* | **BMP280 (`J5`) + BH1750 (`J6`)** | **BMP280 (`J5`) + Aux (`J8`)** | Shared `4.7 kΩ` pull-up to `+3V3` |
| **`10`** | Proximity Power Enable | `EN_SW_PROX` (`U6`, 5× wind IR) | `EN_SW_PROX` (`U6`, 2× rain IR) | `TPS22918` w/ `100 kΩ` pulldown (**OFF at reset**) |
| **`11`** | Spare Expansion (Ex-Halo) | `TP_IO11` Test Pad | `TP_IO11` Test Pad | Freed by Halo removal |
| **`12`** | Spare Expansion (Ex-Halo) | `TP_IO12` Test Pad | `TP_IO12` Test Pad | Freed by Halo removal |
| **`13`** | 5 V Boost Enable | `EN_5V_BOOST` (`U5 TPS61023`) | `EN_5V_BOOST` (`U5 TPS61023`) | `100 kΩ` pulldown (**OFF at reset**) |
| **`14`** | 5 V Switch A Enable | `EN_SW_A` (`U7` → `ZMPT101B`) | `EN_SW_A` (`U7` → `JSN-SR04T`) | `TPS22918` w/ `100 kΩ` pulldown (**OFF at reset**) |
| **`15`** | 5 V Switch B Enable | `EN_SW_B` (`U8` → `MQ135` heater) | `EN_SW_B` (`U8` → `ESP32-CAM`) | `TPS22918` w/ `100 kΩ` pulldown (**OFF at reset**) |
| **`16`** | Single-Wire Sensor | `DHT22_DATA` (`J7.2`) | Unused (`NC`) | `10 kΩ` pull-up to `+3V3`; RMT-driven |
| **`17`** | Ultrasonic Trigger | Unused (`NC`) | `US_TRIG` (`J6.3`) | `3.3 V` push-pull output (valid TTL high for JSN-SR04T) |
| **`18`** | Ultrasonic Echo | Unused (`NC`) | `US_ECHO` (`J6.4`) | `10 kΩ / 18 kΩ` divider (`5 V → 3.21 V`) + `BAT54S` clamp |
| **`19 / 20`** | Native USB `D− / D+` | `USB_DN / USB_DP` (`J1`) | `USB_DN / USB_DP` (`J1`) | `22 Ω` damping + `USBLC6-2SC6` ESD |
| **`21`** | Onboard Heartbeat | `D1` Green Status LED (`1 kΩ`) | `D1` Green Status LED (`1 kΩ`) | Minimal solid/blink bring-up & link indicator |
| **`38–41`** | Wind Gray-Code Bits | `PROX_D0..D3` (`J4.4..J4.7`) | Unused (`NC`) | `1 kΩ` + `10 nF` RC glitch filter per bit |

### 3.4 Power Rail Architecture & Fabrication Settings
- **4-Layer Stackup (`1.6 mm` FR4):** `F.Cu` (Signals + Components) · `In1.Cu` (Solid `GND` Plane) · `In2.Cu` (Split Power Zones: `+3V3` / `+5V` / `VSYS`) · `B.Cu` (Orthogonal Vertical Routing).
- **Load Switch Hierarchy:** Keeping `U5 (5V Boost)` and `U6/U7/U8` pulled down via `100 kΩ` guarantees zero stray draw at reset or deep sleep. On Kapatagan, `J7` places a **`470 µF 10 V`** low-ESR radial bulk capacitor plus **`10 µF` MLCC** within millimeters of the ESP32-CAM connector to eliminate Wi-Fi TX brown-out resets.
- **Fab House Target (JLCPCB / PCBWay):** 4-Layer, `1.6 mm` thickness, `1 oz` outer / `0.5 oz` inner copper, min track/space `0.20 / 0.20 mm` (`≥ 0.18 mm` verified), min via `0.30 / 0.60 mm`, lead-free HASL or ENIG, matte black or emerald green soldermask.

---

## 4. Proximity-Only Mechanical Sensing & 3D Remodeling

### 4.1 Seamless `158 × 90 × 60 mm` Junction-Box Collar Integration
![Seamless 158x90x60 mm Junction Box Cutaway](./docs/images/junction_box_integration.png)

Every 3D-printed superstructure uses identical master interface tolerances derived directly from the owned **`158.0 × 90.0 × 60.0 mm`** (`R = 6.0 mm`) enclosure:
- **Collar Slip Fit (`0.4 mm` overall):** Inner skirt cavity = `158.4 × 90.4 mm` (`R = 6.2 mm`), outer wall = `164.0 × 96.0 mm` (`2.8 mm` solid shell), dropping `10.0 mm` down over the box lid (`Z = 50.0..60.0 mm`).
- **Architectural Shadow-Gap Gasket:** [`junction_box_lid_gasket_tpu.stl`](./cad/shared_3d/junction_box_lid_gasket_tpu.stl) forms an exposed `2.0 mm` black TPU perimeter seam (`Z = 60.0..62.0 mm`) sealing the lid-to-collar interface while giving both nodes a unified commercial parting line.
- **Serviceable Corner Access:** Four `Ø9.8 mm` vertical pockets at `(±73.0, ±39.0)` align over the junction box's corner lid screws and seal flush with [`corner_screw_plugs_x4.stl`](./cad/shared_3d/corner_screw_plugs_x4.stl).
- **Drop-In Internal Sled:** [`internal_electronics_tray.stl`](./cad/shared_3d/internal_electronics_tray.stl) (`144.0 × 76.0 mm`, corner-boss relieved) elevates the `98 × 68 mm` Mainboard PCB on 4× M3 standoffs aligned with the box wall for USB-C gland access, while securing the 18650 cell and peripheral breakout (ZMPT101B or JSN-SR04T driver) side by side.

### 4.2 Unified Optical Proximity Sensing Detail (`7×` TCRT5000 / HW-201)
![Proximity Sensing Detail Across Wind & Rain Heads](./docs/images/proximity_sensing_detail.png)

All 7 mechanical channels use the same **`32.0 × 14.0 × 8.0 mm` TCRT5000 / HW-201** comparator module (`32.4 × 14.4 × 8.4 mm` keyed pockets) spaced at **`3.0–3.3 mm`** from matte-black/white targets behind light-tight shrouds:

#### A. Bundok Wind Vane — 4-Track Staggered Gray-Code (`Ø82 mm` Pod)
To mount four bulky `14 × 8 mm` TCRT5000 boards without physical collisions, sensors sit vertically at **90° angular staggers** across concentric track radii:
- `D3` (MSB): `r = 13.0 mm` @ `0°` (`X = 0, Y = +13.0`) · Track `r = 10..16 mm`
- `D2`: `r = 19.0 mm` @ `90°` (`X = +19.0, Y = 0`) · Track `r = 16..22 mm`
- `D1`: `r = 25.0 mm` @ `180°` (`X = 0, Y = -25.0`) · Track `r = 22..28 mm`
- `D0` (LSB): `r = 31.0 mm` @ `270°` (`X = -31.0, Y = 0`) · Track `r = 28..34 mm`

| Sector | Compass | Center (°) | Gray Code (`D3 D2 D1 D0`) | Sector | Compass | Center (°) | Gray Code (`D3 D2 D1 D0`) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0` | **N** | `0.0°` | `0000` | `8` | **S** | `180.0°` | `1100` |
| `1` | **NNE** | `22.5°` | `0001` | `9` | **SSW** | `202.5°` | `1101` |
| `2` | **NE** | `45.0°` | `0011` | `10` | **SW** | `225.0°` | `1111` |
| `3` | **ENE** | `67.5°` | `0010` | `11` | **WSW** | `247.5°` | `1110` |
| `4` | **E** | `90.0°` | `0110` | `12` | **W** | `270.0°` | `1010` |
| `5` | **ESE** | `112.5°` | `0111` | `13` | **WNW** | `292.5°` | `1011` |
| `6` | **SE** | `135.0°` | `0101` | `14` | **NW** | `315.0°` | `1001` |
| `7` | **SSE** | `157.5°` | `0100` | `15` | **NNW** | `337.5°` | `1000` |

> [!TIP]
> **1:1 Printable Optical Templates & Two-Color STL Included**
> Print either the matte 2-level physical disc [`bundok_gray_code_disc_2color.stl`](./cad/bundok_3d/bundok_gray_code_disc_2color.stl) (filament swap at `Z = 0.8 mm`) OR laminate/glue the exact 300 DPI [`gray_code_disc_1to1.svg`](./cad/optical_templates/gray_code_disc_1to1.svg) onto [`bundok_vane_gray_disc_hub.stl`](./cad/bundok_3d/bundok_vane_gray_disc_hub.stl). Verified across 720 rotation steps: every sector decodes cleanly at center and `±7°`, with strictly single-bit transitions (`HD = 1`) at all 16 boundaries.

#### B. Bundok Anemometer — 8-Stripe Speed Pod (`Ø56 mm` Pod)
One vertical TCRT5000 at `r = 16.0 mm` (`0°`) faces [`bundok_anemo_speed_disc_hub.stl`](./cad/bundok_3d/bundok_anemo_speed_disc_hub.stl) fitted with [`anemo_8stripe_disc_1to1.svg`](./cad/optical_templates/anemo_8stripe_disc_1to1.svg), producing **8 pulses/revolution** (4× resolution over the original reed/2-magnet design, completely balanced):
$$v = a + b \cdot f, \qquad f = \frac{\text{pulses}}{8 \cdot \Delta t}$$

#### C. Kapatagan Tipping Bucket — Dry Rear Dual-Proximity Cartridge + Real Funnel Area
Remodeled directly from the original `TIPPING BUCKET` meshes:
- **Balanced Optical Target Flag:** [`kapatagan_tipping_bucket_prox.stl`](./cad/kapatagan_3d/kapatagan_tipping_bucket_prox.stl) unions a centered, symmetric `11.0 × 18.0 × 2.0 mm` matte-white blade (`X = [-5.5, +5.5]`, `R_arm = 55 mm` above pivot `Z = 5.0 mm`) onto the rear vertical trigger arm. At the bucket's **`±6.0°`** mechanical stops, the flag swings **`±6.8 mm`**.
- **Dry Rear Sensor Cartridge:** [`kapatagan_prox_sensor_cartridge.stl`](./cad/kapatagan_3d/kapatagan_prox_sensor_cartridge.stl) anchors down into the collar deck at `Z = 82.0 mm` behind the wet basin (`Y_local = -33.2..-16.5`) under a drip hood, placing `PROX_RAIN_L` (`GPIO4`) at `X = -8.0 mm` and `PROX_RAIN_R` (`GPIO5`) at `X = +8.0 mm` (`3.3 mm` optical gap):
  - **Left Rest (`-6.0°`):** `(L, R) = (1, 0)`
  - **Mid-Tip (`0.0°`):** `(L, R) = (0, 0)`
  - **Right Rest (`+6.0°`):** `(L, R) = (0, 1)`
  - **Counting Rule:** Increment `1` tip ONLY on clean transition `(1,0) → (0,1)` or `(0,1) → (1,0)` (with `50 ms` debounce). Zero reed bounce, zero magnetic drag, automatic jam detection if stuck in `(0,0)`, and single-sensor fallback if one module fails.
- **Measured Real Funnel Catch Area:** Measuring [`tipping bucket_funnel.stl`](./TIPPING%20BUCKET/tipping%20bucket_funnel.stl) at its top knife-edge (`Z = 115.95 mm`) yields an inner mouth of **`128.8 × 66.6 mm` (`R = 20.5 mm`)**:
  $$A_{\text{catch}} = 8{,}216.8\text{ mm}^2 = 82.17\text{ cm}^2 \implies 1\text{ mm rain} = 8.22\text{ mL}, \quad 0.2\text{ mm tip} = 1.64\text{ mL}$$

### 4.3 Remodeled 3D Assemblies, Interactive Blender Studio File & Print Job Matrix

> [!TIP]
> **Ready-to-Slice Print Pack ([`3D_PRINT_READY/`](./3D_PRINT_READY/)) & Step-by-Step Build Manual:** Every STL needed to print both complete nodes—including physical duplicate STL files for multi-quantity parts (`2×` electronics trays, `2×` corner plug plates, `2×` TPU lid gaskets, `3×` anemometer cups)—plus 1:1 optical sticker templates is organized by filament profile with exact `L × W × H` dimensions and slicer settings in [`PRINT_CHECKLIST.md`](./3D_PRINT_READY/PRINT_CHECKLIST.md) (generated via [`compile_3d_print_pack.py`](./scripts/compile_3d_print_pack.py)). Follow [`ASSEMBLY_AND_SENSOR_SETUP_GUIDE.md`](./ASSEMBLY_AND_SENSOR_SETUP_GUIDE.md) for the complete linear 3D printing, bearing, enclosure, and sensor calibration walkthrough.

> **Interactive Blender 4.5 Scene:** Open [`batangan_grid_v3_studio.blend`](./cad/batangan_grid_v3_studio.blend) in Blender 4.5+ to inspect every part in organized collections (`01_Studio_Stage`, `02_Kapatagan_Node`, `03_Bundok_Node`, `04_Cameras`) with 6 pre-aimed Cycles cameras.

![Whole Two-Node Setup Multi-Angle Studio Gallery](./docs/images/whole_setup_gallery.png)
![Collar Seam & Proximity Integration Close-Up](./docs/images/whole_setup_collar_closeup.png)

Full-resolution standalone views: [Rear-Left 3/4](./docs/images/whole_setup_rear_34.png) · [Top-Down Overview](./docs/images/whole_setup_top_overview.png) · [Low-Angle Tabletop Hero](./docs/images/whole_setup_low_hero.png) · [Right-Side Kuryente Profile](./docs/images/whole_setup_side_profile.png) · [Collar & Window Close-Up](./docs/images/whole_setup_collar_closeup.png)

![Bundok Node 3D Assembly](./docs/images/bundok_3d_assembly.png)
![Kapatagan Node 3D Assembly](./docs/images/kapatagan_3d_assembly.png)

| Print Job | STL Files Included | Material / Color | Layer / Infill / Walls | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Shared-1** | [`internal_electronics_tray.stl`](./cad/shared_3d/internal_electronics_tray.stl) *(×2)*, [`corner_screw_plugs_x4.stl`](./cad/shared_3d/corner_screw_plugs_x4.stl) *(×2)* | White or Grey PETG | `0.2 mm` / `20%` / `3` | Tap PCB bosses for `M3` screws or heat-set inserts. |
| **Shared-2** | [`junction_box_lid_gasket_tpu.stl`](./cad/shared_3d/junction_box_lid_gasket_tpu.stl) *(×2)* | **Black TPU 95A** | `0.2 mm` / `100%` / `3` | Creates the exposed `2 mm` shadow-gap seal seam. |
| **Bundok-1** | [`bundok_junction_climate_collar.stl`](./cad/bundok_3d/bundok_junction_climate_collar.stl), [`bundok_nameplate.stl`](./cad/bundok_3d/bundok_nameplate.stl) | White ASA/PETG | `0.2 mm` / `25%` / `3` | Tree supports for louver overhang & MQ135 bridge. |
| **Bundok-2** | [`bundok_wind_bar_bottom.stl`](./cad/bundok_3d/bundok_wind_bar_bottom.stl), [`bundok_wind_bar_top.stl`](./cad/bundok_3d/bundok_wind_bar_top.stl), [`bundok_pod_service_caps.stl`](./cad/bundok_3d/bundok_pod_service_caps.stl) | White ASA/PETG *(Black paint inside pods)* | `0.2 mm` / `20%` / `3` | Preserves `200.0 mm` vane-to-anemo axis span. |
| **Bundok-3** | [`bundok_vane_gray_disc_hub.stl`](./cad/bundok_3d/bundok_vane_gray_disc_hub.stl), [`bundok_anemo_speed_disc_hub.stl`](./cad/bundok_3d/bundok_anemo_speed_disc_hub.stl), [`bundok_rotor_axle_couplers.stl`](./cad/bundok_3d/bundok_rotor_axle_couplers.stl) + orig `Vane.stl`, `VaneTip.stl` (`100%`), `AnemoFlyersMount.stl`, `3× AnemoFlyer.stl` | White PETG/ASA | `0.2 mm` / `15%` *(Tip `100%`)* | Hubs ride strictly between `3×8×4` bearings (`Z < 19.5 mm`). |
| **Bundok-4** | [`bundok_gray_code_disc_2color.stl`](./cad/bundok_3d/bundok_gray_code_disc_2color.stl), [`bundok_kuryente_side_panel.stl`](./cad/bundok_3d/bundok_kuryente_side_panel.stl) | Matte Black + White Swap | `0.16 mm` / `100%` | Or glue `gray_code_disc_1to1.png` onto flat black disc. |
| **Kapatagan-1** | [`kapatagan_junction_drain_collar.stl`](./cad/kapatagan_3d/kapatagan_junction_drain_collar.stl), [`kapatagan_river_eye_dock.stl`](./cad/kapatagan_3d/kapatagan_river_eye_dock.stl), [`kapatagan_nameplate.stl`](./cad/kapatagan_3d/kapatagan_nameplate.stl) | White ASA/PETG | `0.2 mm` / `25%` / `3` | Closes old 20 mm leg gap; twin dry-routed drain spouts. |
| **Kapatagan-2** | [`kapatagan_enclosure_sleeve_window.stl`](./cad/kapatagan_3d/kapatagan_enclosure_sleeve_window.stl), [`kapatagan_funnel_debris_screen.stl`](./cad/kapatagan_3d/kapatagan_funnel_debris_screen.stl), [`kapatagan_ilog_ultrasonic_cap.stl`](./cad/kapatagan_3d/kapatagan_ilog_ultrasonic_cap.stl) + orig `tipping bucket_funnel.stl`, `tipping_bucket_legs` | White PETG/ASA | `0.2 mm` / `20%` / `3` | Glue `78×46×2 mm` clear acrylic into sleeve window. |
| **Kapatagan-3** | [`kapatagan_tipping_bucket_prox.stl`](./cad/kapatagan_3d/kapatagan_tipping_bucket_prox.stl) | **Matte White PETG** | `0.16 mm` / `20%` / `3` | White blade reflects IR cleanly at `3.3 mm` gap. |
| **Kapatagan-4** | [`kapatagan_prox_sensor_cartridge.stl`](./cad/kapatagan_3d/kapatagan_prox_sensor_cartridge.stl), [`kapatagan_eye_cam_pod.stl`](./cad/kapatagan_3d/kapatagan_eye_cam_pod.stl) | Slate / Dark Grey PETG | `0.2 mm` / `25%` / `3` | Bolts straight onto `Z = 82 mm` rear dry deck. |

---

## 5. Dual BMP280 Barometric & Environmental Subsystem

Putting a **Bosch BMP280** (`I²C 0x76` default / `0x77` alt, verified Chip ID **`0x58`**) on **BOTH** Bundok (`J5`) and Kapatagan (`J5`) solves three critical field and bench issues from v2:

1. **Barometric Differential (`ΔP = P_Bundok − P_Kapatagan`) & Drift Check:**
   - During bench calibration side by side, both nodes compute a one-time elevation/sea-level offset. If `|P_Bundok - P_Kapatagan| > 1.5 hPa` for >10 minutes on the same table, the dashboard flags `barometer-doubtful` for inspection.
   - In field deployment (highland Bundok vs plain Kapatagan), `ΔP` reflects real elevation pressure gradient plus local front passages (`3-hour trend`).
2. **Bundok Dual-Thermometer Verification:**
   - Bundok houses its `BMP280` and `DHT22` inside the same `45°` sun-louvered climate collar tower (`Z = 74..114 mm`). If `|T_BMP280 - T_DHT22| > 1.5 °C` for 10 minutes, Bundok marks `sensor-doubtful` on its climate tile.
3. **Autonomous Kapatagan Speed-of-Sound Compensation:**
   - Kapatagan's `Ilog` river ultrasonic sensor (`JSN-SR04T`) no longer depends on Bundok's radio link to know air temperature: it uses **`T_local = T_BMP280_Kapatagan`** directly to compute:
     $$c = 331.3 + 0.606 \cdot T_{\text{local}} \quad (\text{m/s}), \qquad d = \frac{c \cdot t_{\text{echo}}}{2}$$

---

## 6. Coast (Baybay), Power (Kuryente), River (Ilog) & Eye Subsystems

### 6.1 Baybay (Coast Air — Bundok Node)
- **DHT22 (`GPIO16`):** Sampled every `10 s` via ESP-IDF RMT peripheral (immune to Wi-Fi interrupt jitter), `1` automatic retry, dropping failed frames cleanly instead of emitting zeros.
- **MQ135 (`GPIO7` ADC1 via `SW_B`):** Heater draws `~150 mA @ 5 V` (`~0.8 W`). Lives inside its **thermally isolated side wing pod** (`X = -62 mm`, separated by a double air-gap baffle from `BMP280/DHT22`). Runs ONLY in **Live mode** (`SW_B = ON`), after a 24-hour initial burn-in and `≥10 minute` showcase preheat. Reports a temperature/humidity-compensated **relative air index** (`R_s / R_clean`) — **never raw ppm**.

### 6.2 Kuryente (Power — Bundok Node)
> [!CAUTION]
> **BENCH SAFETY RULE — LOW VOLTAGE ONLY (`12 V AC` ISOLATED)**
> The prototype NEVER connects to `120/230 V` mains. Use a **sealed `12 V AC` wall transformer** (verify AC output, not DC!) wired into [`bundok_kuryente_side_panel.stl`](./cad/bundok_3d/bundok_kuryente_side_panel.stl) (`LOW VOLTAGE ONLY` barrel jack + `10 kΩ` sag/swell potentiometer + outage toggle switch). Field deployment requires certified mains-side isolation and a licensed electrician.

- Samples `200 ms @ 2 kHz` (`400` samples = `12` cycles of `60 Hz`) once per second, subtracting measured DC midpoint offset to compute true-RMS `V_ac` and zero-crossing frequency `f_ac`. Defaults: **anomalous** outside `±10%` of nominal; **outage** after `2 s` without waveform.

### 6.3 Ilog (River Level — Kapatagan Node)
- A clear `Ø75 mm` bore (`~450 mm` tall) tube seats into [`kapatagan_river_eye_dock.stl`](./cad/kapatagan_3d/kapatagan_river_eye_dock.stl) with a raised `4 mm` spill lip, base drain tap notch, overflow safety hole at `18 cm` (guaranteeing water never enters the `JSN-SR04T`'s **`25 cm` top blind zone**), and printed scale strip.
- Cross-section `A = 44.18 cm²`: a `50 mL` pour raises level by `~1.1 cm`; a `250 mL` pour over `20 s` produces a `~5.7 cm` jump (`~17 cm/min` rise rate). Level uses the **median of 5 pings**; any blind-zone/timeout ping displays `no reading`, never zero.
- **Tube Pre-Check:** Before gluing the dock, test the physical tube at 3 water levels; require `≤1 cm` spread over `60 s` (fallback to wide open tray ≥25 cm below transducer if wall echo occurs).

### 6.4 Eye (Event-Triggered Snapshot — Kapatagan Node)
- An `AI-Thinker ESP32-CAM` (`OV2640`) sits inside [`kapatagan_eye_cam_pod.stl`](./cad/kapatagan_3d/kapatagan_eye_cam_pod.stl) on the dock boom aimed strictly at the river column scale strip (**privacy guardrail: never aimed at visitors; 10-image ring buffer; visible stage notice; flash LED permanently disabled**).
- Switched completely OFF (`0 mA`) via `U8 SW_B (GPIO15)`. On trigger (`Flood watch`, `Storm watch`, or `Snapshot` button), Kapatagan powers `J7` (`470 µF` bulk cap prevents brown-out), the camera boots, joins `BatanganGrid-Demo`, drops initial AEC frames, POSTs an SVGA JPEG (`30–60 KB`), and Kapatagan shuts `SW_B` OFF within `<10 s`.

---

## 7. Unified Firmware, ESP-NOW Packet & Link Rules

### 7.1 Telemetry Flow & 48-Byte ESP-NOW Packet
Both nodes share one fixed Wi-Fi channel (`1`, `6`, or `11` picked by venue scan) as required for simultaneous ESP-NOW + SoftAP on ESP32-S3. Bundok transmits one **48-byte** packed binary struct every `1 s` (Live) or `60 s` (Eco):

```text
[ Header (10 B): ver(1) | node_id(1) | seq(2) | uptime_s(4) | vbat_mV(2) ]
[ Flags  (4 B): sensor_valid_mask(2) | fault_bits(2) ]
[ Bundok (14 B): wind_mean_cms(2) | wind_gust_cms(2) | dir_sector(1) | flags(1) | p_bmp280_pa(4) | t_bmp280_c100(2) | lux_raw(2) ]
[ Baybay (8 B): dht_rh_10(2) | dht_t_c100(2) | mq135_rel_x100(2) | resv(2) ]
[ Kuryente (8 B): v_rms_mv(4) | freq_hz_x100(2) | outage_flag(1) | crc8(1) ]  --> Total = 44..48 B
```

### 7.2 Head States & Local Thresholds
Each of the 6 heads displays **Normal**, **Anomalous**, **Reported**, or **Unknown** (with message age; turns **Unknown** after 3 missed intervals — never stays green silently!).

| Head | Local Trigger Condition | Placeholder Default |
| :--- | :--- | :--- |
| **Bundok** | Gust over limit or rapid 3 h pressure drop | `10.0 m/s` gust · `-3.0 hPa / 3 h` |
| **Baybay** | High RH paired with elevated air index | `RH ≥ 85%` and `air_index ≥ 1.5× baseline` |
| **Kuryente** | Out-of-band voltage or waveform lost | Outside `±10%` nominal · outage `≥ 2 s` |
| **Kapatagan** | PAGASA hourly rainfall bands *(DEMO scaled)* | Yellow `7.5–15`, Orange `15–30`, Red `≥ 30 mm/h` *(>100 mm/h flagged out-of-range)* |
| **Ilog** | Fast rise rate or watch level exceeded | Rise `> 3 cm/min` · level `≥ 12 cm` |
| **Eye** | Event-driven rate limit | `1` snapshot per event (`≤ 1 / min`) |

### 7.3 Four Stage Link Rules ("Link the Senses")

```mermaid
flowchart TD
    R1["STORM WATCH<br/>Kapatagan ≥ Yellow AND Bundok Gust > Limit"] --> A1["Dashboard Amber Banner + Dual Evidence"]
    R2["FLOOD WATCH<br/>Rain ≥ Yellow (within lag window) AND Ilog Rise > Limit"] --> A2["Dashboard Blue Flood Alert + Eye Snapshot Triggered"]
    R3["LINE CHECK<br/>Kuryente Anomalous AND (Gust > Limit OR River ≥ Watch)"] --> A3["Elevate Kuryente Tile to 'INSPECT FIRST'"]
    R4["CORROSION CHECK<br/>Baybay RH ≥ Limit (10 min / 60 s DEMO) AND Air Index > Base"] --> A4["Tag Baybay Tile 'MOISTURE & CORROSION RISK'"]
```

### 7.4 Dashboard (`BatanganGrid-Demo`) & Power Modes
- **Dashboard:** Hosted locally on Kapatagan (`192.168.4.1`, QR code on nameplate) over WebSocket: 6 live state tiles + message age, 16-point compass rose + gust history, rain gauge tip animation, river scale & rise-rate chart, dual-BMP280 `ΔP` barometric comparison card, voltage/frequency oscilloscope, latest Eye snapshot beside trigger event, CSV ring-buffer export, and buttons for **`Set north`**, **`Zero river`**, **`Snapshot`**, **`DEMO mode`**, and **`Rain advisory`**.
- **Power Modes (Improved by Halo Removal):**
  - **Live Mode (Demo):** `4 Hz` vane, continuous speed IR, MQ135 heater ON (`~150 mA @ 5 V`), `1 s` packets. Removing the 16 SK6812 LEDs saves **`~150–400 mA` peak per node**, allowing Kapatagan USB-C stability and longer Bundok battery showcase runs.
  - **Eco Mode (Field Battery):** `SW_PROX` pulses `5 ms` every `1 s` for vane, `5 s/min` speed sample window, MQ135 OFF, `60 s` ESP-NOW packets, target **`≤ 25 mA` average** (`≥ 5 days` on one `3000 mAh` 18650 without solar).

> [!TIP]
> **City-Wide Digital Twin & Deep Learning Command Center ([`dashboard/`](./dashboard/)):** Run `npm.cmd run dev` inside `dashboard/` to launch the interactive Batangas City 3D Digital Twin (Calumpang River basin, Batangas Bay coastline, live `2 | 12 | 32` node deployment scaling, `Batangan-STGNN` priority attention mapping with explainable SHAP drivers, and interactive `Bundok` / `Kapatagan` 3D hardware twins exported via [`export_web_glb_models.py`](./scripts/export_web_glb_models.py)).

---

## 8. Complete Calibration & Validation Test Matrix

*(Every target below is a prototype verification benchmark; all v2 Halo tests removed and dual-BMP280 + dual-proximity checks added.)*

| Test | Stimulus & Reference | Pass Target |
| :--- | :--- | :--- |
| **Dual BMP280 Sync** | Read Chip ID on both nodes; compare side by side for 24 h against official local barometer | Both IDs `= 0x58`; `\|P_Bundok - P_Kapatagan\| ≤ 1.0 hPa` after offset; `±1.5 hPa` vs ref |
| **Rain Tip Volume** | Steady drip at `~0.7`, `2.7`, `8.2 mL/min` (`≈ 5, 20, 60 mm/h` for `82.17 cm²` funnel), weighed to `0.1 g` | `mm/tip` within `3%` of `0.2 mm`; flow spread `< 5%` (else intensity curve) |
| **Dual-Prox Bucket** | `100` slow & fast hand tips alternating `(1,0) ↔ (0,1)` | Exactly `100` tips counted, `0` bounces, `0` missed tips |
| **Wind Speed** | Bench fan at `≥4` speeds vs handheld reference anemometer | Fit `v = a + b·f` with `R² ≥ 0.99`; error `≤ 0.5 m/s` or `5%` |
| **Wind Direction** | Printed `16`-sector protractor on `gray_code_disc_1to1`: center and `±7°` (`48` pts) + slow `360°` sweep | All `48` pts exact; `100%` of transitions flip `1` bit (`HD = 1`) |
| **IR Sunlight Reject** | `100` hand turns of cups under direct sun or bright lamp `20 cm` away | `800` pulses exact (`8/rev`); zero corruption of Gray bits |
| **North Offset** | Set North on dashboard, power-cycle Bundok, re-check | Stored sector offset persists identically after reboot |
| **Humidity & ΔT** | Saturated salt jar (`~75% RH @ 25°C`, 8 h) + compare `DHT22` vs `BMP280` temps | Within `±5% RH`, `±1°C`; `\|T_BMP280 - T_DHT22\| ≤ 1.5°C` |
| **Air Index (MQ135)** | `≥10 min` preheat baseline; hold alcohol swab `10 cm` from isolated pod vent `30 s` | Crosses threshold `< 30 s`; recovers `< 10%` of baseline within `5 min` |
| **AC Rig (Kuryente)** | `3` pot steps vs true-RMS multimeter on `12 V AC` feed; flip outage switch | Within `±2%` voltage; `60 ± 0.5 Hz`; outage flagged `< 2 s` |
| **River Level (Ilog)** | Scale strip at `5` depths + timed `100–250 mL` pours (`44.18 cm²` tube) | Within `±1 cm`; `60 s` static spread `≤ 1 cm`; rise rate within `20%` |
| **Eye Camera** | `10` back-to-back triggers (`Snapshot` + `Flood watch`) with 2 clients attached | JPEG on dashboard `< 10 s` each time; scale legible; `0` resets; `SW_B` cuts to `0 mA` |
| **Link Rules & Health** | Trigger all `4` rules; switch Bundok OFF, then ON; reboot Kapatagan mid-pour | Rules fire `< 2 s`; Bundok tiles go `Unknown` in `3` intervals; `0` lost tips |
| **Power Budget** | Bench ammeter in Eco & Live modes | Eco average `≤ 25 mA`; Live runtime documented |
| **Splash Test** | `10 min` shower spray over both `158×90×60` assemblies + TPU seams + collar ports | **Zero water ingress** inside junction boxes, dry rear bucket cartridge, or pods |

---

## 9. Build Gates, 7-Beat Showcase Runbook & Stage Kit

### 9.1 Five Phase Gates (12-Week Schedule)
1. **Gate 1 (Wk 3):** All sensors + dual BMP280 + 7× TCRT5000 read cleanly on ESP32-S3 dev boards; ESP-NOW link holds; `5 V` rail survives ESP32-CAM + MQ135 peak without brown-out; Ilog clear tube echo spread `≤ 1 cm`.
2. **Gate 2 (Wk 5):** PCB DRC & dummy-PLA fit checks pass inside `158 × 90 × 60 mm` box trays → **Order 5× assembled 4-layer PCBs**. *(Fallback: if fab lead time exceeds schedule, run show on dev boards inside printed trays.)*
3. **Gate 3 (Wk 9):** Assembled PCBs boot, all 6 heads active inside remodeled white housings + black TPU seams.
4. **Gate 4 (Wk 11):** Calibration table passes 100%, 4 link rules verified, splash test bone dry.
5. **Gate 5 (Wk 12):** Two clean end-to-end showcase rehearsals.

### 9.2 7-Beat Live Showcase Runbook (~6 Minutes + Q&A)

| Beat | Audience Sees on Node & Dashboard | Proposal Claim Proven | Bench Stimulus |
| :--- | :--- | :--- | :--- |
| **1. Reveal (0:30)** | Two matching `158×90×60` nodes side-by-side (`2 mm` black TPU seams, zero loose wires), green onboard status LEDs steady, QR code scanned to open 6 green tiles + synced dual-BMP280 `ΔP` barometers | One shared core, six senses, dual barometer sync | None |
| **2. Wind & Light (0:45)** | Dashboard compass needle tracks wind direction smoothly; 3 s gust climbs; covering `BH1750` window drops ambient lux & switches day/night context | Proximity Gray-code & 8× speed sensing + light context | 3-speed fan from 3 angles + hand over window |
| **3. Rain (0:45)** | Bucket tips cleanly ~30 times visible through Kapatagan's front window (`~6.08 mm` from `50 mL`); dashboard tip counter animates live | Magnet-free optical tipping bucket rainfall in mm | `50 mL` syringe / drip bottle |
| **4. Link the Senses (1:15)** | Fan + pour triggers **Storm Watch** (amber banner on dashboard). Adding `250 mL` to Ilog tube (`~5.7 cm` rise in `20 s`) triggers **Flood Watch** (blue alert banner) + Eye snaps JPEG of tube scale! | Cross-module corroboration & event-triggered camera | Fan + `50 mL` pour + `250 mL` river pour |
| **5. Power (0:45)** | With fan spinning, dialing `12 V AC` pot down turns Kuryente anomalous; **Line Check** elevates tile to *Inspect First*. Toggle switch logs outage. | Isolated AC fault linked to wind/flood exposure | `10 kΩ` knob & outage switch on `12 V AC` panel |
| **6. Coast Air (0:45)** | Warm water cup climbs Baybay RH; waving alcohol swab near isolated MQ135 pod triggers **Corrosion Check** tag while `BMP280/DHT22` stay unheated! | Thermally isolated air-quality & dampness context | Covered warm cup + alcohol swab |
| **7. Silence Is Not Health (0:45)** | Switch Bundok OFF: within `3` intervals all 3 Bundok tiles turn grey **Unknown (last seen 20 s ago)** while Kapatagan continues local rain, river, and local `BMP280` `c(T)` compensation! | Unobserved zones flagged honestly as blind spots | Bundok power switch OFF |

### 9.3 Stage Kit & Rehearsal Checklist
- **Stage Kit:** 3-speed USB fan, `50 mL` drip bottle + `250 mL` pitcher + catch tray + towel, USB-C hub cable for Kapatagan + USB power bank backup for Bundok *(MQ135 preheated ≥10 min)*, sealed `12 V AC` adapter, warm water cup, alcohol swab *(no open flames near plastics)*, demo tablet/laptop + phone QR scanner, architecture poster + visible camera notice, spares (`18650`, `2× TCRT5000`, `DHT22`, `BMP280`, `ESP32-CAM`, spare mainboard), offline screen recording fallback.
- **Rehearsal Rules:** Run full 7-beat script twice; clear `DEMO` counters and drain Ilog column before each run; scan venue Wi-Fi to lock quietest of Ch `1/6/11`; state honestly aloud that stimuli are bench tests, air index is relative, AC rig is `12 V` low voltage, and Batangan Grid is an advisory layer.

---

## 10. Risk Register, Open Bench Checks & CC BY 4.0 Attribution

| Risk | Effect | v3.0 Engineering Mitigation |
| :--- | :--- | :--- |
| **IR Prox vs Ambient Sunlight** | False wind/rain triggers | All 7 TCRT5000 sensors sit inside matte-black internal pods/hooded cartridges; daylight check mandatory in §8 |
| **Bucket Flag Alignment / Moisture** | Missed rain tips | Dry rear cartridge sealed behind wet zone w/ anti-splash hood; dual `(1,0)↔(0,1)` verification flags jams |
| **MQ135 Heat Bias / Drain** | Biased climate T or dead cell | Offset `≥50 mm` in air-gapped side wing pod; `SW_B` active in Live mode only |
| **ESP32-CAM Brown-Out** | Hub resets on snapshot | Dedicated `JST-PH` feed (`SW_B`) + on-board `470 µF` bulk cap + `1` retry + zero-image graceful UI |
| **BMP280 vs BMP180/BME280 Clones** | Wrong calibration curve | Firmware checks Chip ID `0x58` at boot and warns if mismatch (`0x55` BMP180 / `0x60` BME280) |
| **Ultrasonic Tube Wall Echo** | Jumpy river reading | Pre-test clear `Ø75 mm` tube at 3 depths (`≤1 cm` spread); overflow hole enforces `25 cm` blind zone |
| **Water Ingress at Junction Box** | Shorted PCB | `10 mm` stepped collar skirt + `2.0 mm` black TPU gasket + twin external spouts + conformal coating + `10 min` splash check |
| **Open Field Checks** | Calibration variance | Verify exact `V_tip` across 3 drip rates; inspect physical `158×90×60` box internal screw boss heights before final tray print |

> [!NOTE]
> **CC BY 4.0 Attribution Notice**
> Mechanical wind head foundations derive from **"Weather Station One, Part 5 — The Wind Vane and Anemometer" by Harry (Printables, CC BY 4.0)**. Version 3.0 modifications include: replacement of all reed switches, magnets, and AS5600 sensors with unified `TCRT5000` proximity optical pods (`Ø82 mm` 4-track Gray vane + `Ø56 mm` 8-stripe anemometer + dry rear dual-proximity tipping bucket cartridge), seamless `158 × 90 × 60 mm` junction box integration collars with TPU shadow-gap seals, dual `BMP280` louvered micro-climate pods, removal of the LED Halo system, and custom 4-layer ESP32-S3 electronics. Include this notice on the nameplate back, `README`, and dashboard About page.
