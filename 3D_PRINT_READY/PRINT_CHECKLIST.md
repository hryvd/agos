# Batangan Grid v3.0 — Complete 3D Print Pack Checklist

**Pack Contents:** **33 watertight STLs** (including all physical multi-quantity duplicates) + **4 optical 1:1 printable template files** covering both **Bundok** (upland weather node) and **Kapatagan** (flood/rain node).  
**Estimated Solid Polymer Volume (all 33 parts combined):** `1611.6 cm^3` (~1.25 g/cm^3 PETG).

> [!IMPORTANT]
> **Owned Non-Printable Hardware Excluded:** Your 2x owned **`158 × 90 × 60 mm` IP65 ABS/PC waterproof junction boxes** (along with electronics PCBs, 7x HW-201/TCRT5000 optical modules, 4x 3x8x4 mm (693ZZ/MR83ZZ) miniature bearings, M3 hardware, and solar panels) are intentionally omitted from this print folder. Zero v2 LED Halo diffusers, reed mounts, or AS5600 brackets are present.

## Physical Duplicate Parts Summary

| Part Family | Qty | Included Duplicate Filenames | Where Used |
| :--- | :---: | :--- | :--- |
| Internal Electronics Tray | **2x** | `internal_electronics_tray_1of2_Bundok.stl`, `internal_electronics_tray_2of2_Kapatagan.stl` | Both `158 × 90 × 60 mm` junction boxes |
| Corner Screw Plugs (4 plugs/plate) | **2x plates (8 plugs)** | `corner_screw_plugs_x4_plate_1of2_Bundok.stl`, `corner_screw_plugs_x4_plate_2of2_Kapatagan.stl` | Conceals 4 lid corner screws per box |
| IP65 Lid Perimeter Gasket (TPU) | **2x** | `junction_box_lid_gasket_tpu_1of2_Bundok.stl`, `junction_box_lid_gasket_tpu_2of2_Kapatagan.stl` | Lid groove seal on both boxes |
| Anemometer Rotor Cup | **3x** | `bundok_orig_AnemoFlyer_cup_1of3.stl`, `..._2of3.stl`, `..._3of3.stl` | 3-cup rotor assembly on Bundok |

## Folder 01 — Structural White PETG / ASA (23 STLs)

Batch these across build plates in UV-stabilized Matte/White PETG or ASA (240 °C / 80 °C bed for PETG). Zero internal supports inside rain funnel or vane bores.

| Print | File | Node | Dimensions (L x W x H mm) | Vol (cm^3) | Material / Settings | Notes |
| :---: | :--- | :--- | :---: | :---: | :--- | :--- |
| [ ] | [`internal_electronics_tray_1of2_Bundok.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/internal_electronics_tray_1of2_Bundok.stl) | Bundok (1 of 2) | `144.00 × 76.00 × 16.80` | `42.0` | White PETG / ASA · 0.20 mm · 25% · Sup: None | Flat down; M3 brass heat-set inserts after print |
| [ ] | [`internal_electronics_tray_2of2_Kapatagan.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/internal_electronics_tray_2of2_Kapatagan.stl) | Kapatagan (2 of 2) | `144.00 × 76.00 × 16.80` | `42.0` | White PETG / ASA · 0.20 mm · 25% · Sup: None | Flat down; M3 brass heat-set inserts after print |
| [ ] | [`corner_screw_plugs_x4_plate_1of2_Bundok.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/corner_screw_plugs_x4_plate_1of2_Bundok.stl) | Bundok (1 of 2, 4 caps) | `27.40 × 27.40 × 6.80` | `1.1` | White PETG / ASA · 0.16 mm · 40% · Sup: None | Prints 4 corner screw plugs on one plate |
| [ ] | [`corner_screw_plugs_x4_plate_2of2_Kapatagan.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/corner_screw_plugs_x4_plate_2of2_Kapatagan.stl) | Kapatagan (2 of 2, 4 caps) | `27.40 × 27.40 × 6.80` | `1.1` | White PETG / ASA · 0.16 mm · 40% · Sup: None | Prints 4 corner screw plugs on one plate |
| [ ] | [`bundok_junction_climate_collar.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/bundok_junction_climate_collar.stl) | Bundok | `164.00 × 96.00 × 74.00` | `277.4` | White PETG / ASA · 0.20 mm · 25% · Sup: Minimal (buildplate only) | Louvered BMP280 + DHT22 tower, BH1750 shoulder pod & isolated MQ135 wing on 158x90x60 box |
| [ ] | [`bundok_wind_bar_bottom.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/bundok_wind_bar_bottom.stl) | Bundok | `269.00 × 82.00 × 54.00` | `344.4` | White PETG / ASA · 0.20 mm · 30% · Sup: Buildplate only (sensor bay overhang) | Houses 4x TCRT5000 vane + 1x TCRT5000 anemometer bays |
| [ ] | [`bundok_wind_bar_top.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/bundok_wind_bar_top.stl) | Bundok | `269.00 × 82.00 × 20.00` | `76.0` | White PETG / ASA · 0.20 mm · 30% · Sup: None | Upper shroud & bearing clamp for wind crossbar |
| [ ] | [`bundok_pod_service_caps.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/bundok_pod_service_caps.stl) | Bundok | `133.00 × 78.00 × 7.50` | `25.0` | White PETG / ASA · 0.16 mm · 30% · Sup: None | Snap/screw service covers for wind optical sensor pods |
| [ ] | [`bundok_vane_gray_disc_hub.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/bundok_vane_gray_disc_hub.stl) | Bundok | `70.40 × 70.40 × 8.50` | `8.5` | White PETG / ASA · 0.16 mm · 35% · Sup: None | Matches M3 vane axle (3x8x4 mm bearings) to Gray-code optical disc |
| [ ] | [`bundok_anemo_speed_disc_hub.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/bundok_anemo_speed_disc_hub.stl) | Bundok | `46.00 × 46.00 × 8.50` | `4.0` | White PETG / ASA · 0.16 mm · 35% · Sup: None | Carries 8-sector reflective sticker under anemometer |
| [ ] | [`bundok_rotor_axle_couplers.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/bundok_rotor_axle_couplers.stl) | Bundok | `65.60 × 25.60 × 14.00` | `12.6` | White PETG / ASA · 0.16 mm · 50% · Sup: None | M3 axle couplers (above 3x8x4 mm bearings) for vane & anemometer rotors |
| [ ] | [`bundok_orig_Vane.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/bundok_orig_Vane.stl) | Bundok (CC BY 4.0 orig) | `94.75 × 38.00 × 80.00` | `21.2` | White PETG / ASA · 0.20 mm · 15% · Sup: None | Wind vane body (Weather Station One Part 5) |
| [ ] | [`bundok_orig_AnemoFlyersMount.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/bundok_orig_AnemoFlyersMount.stl) | Bundok (CC BY 4.0 orig) | `38.00 × 38.00 × 32.35` | `21.3` | White PETG / ASA · 0.20 mm · 25% · Sup: None | 3-arm anemometer hub (Weather Station One Part 5) |
| [ ] | [`bundok_orig_AnemoFlyer_cup_1of3.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/bundok_orig_AnemoFlyer_cup_1of3.stl) | Bundok (Cup 1 of 3) | `93.22 × 36.20 × 50.62` | `8.5` | White PETG / ASA · 0.20 mm · 15% · Sup: Minimal / brim recommended | Print all 3 cups identically for rotor balance |
| [ ] | [`bundok_orig_AnemoFlyer_cup_2of3.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/bundok_orig_AnemoFlyer_cup_2of3.stl) | Bundok (Cup 2 of 3) | `93.22 × 36.20 × 50.62` | `8.5` | White PETG / ASA · 0.20 mm · 15% · Sup: Minimal / brim recommended | Print all 3 cups identically for rotor balance |
| [ ] | [`bundok_orig_AnemoFlyer_cup_3of3.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/bundok_orig_AnemoFlyer_cup_3of3.stl) | Bundok (Cup 3 of 3) | `93.22 × 36.20 × 50.62` | `8.5` | White PETG / ASA · 0.20 mm · 15% · Sup: Minimal / brim recommended | Print all 3 cups identically for rotor balance |
| [ ] | [`kapatagan_junction_drain_collar.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/kapatagan_junction_drain_collar.stl) | Kapatagan | `179.00 × 104.00 × 38.00` | `240.1` | White PETG / ASA · 0.20 mm · 25% · Sup: Buildplate only (drain apron) | Seamless base collar, left louvered BMP280 bay, dry wire conduit & twin drain spouts |
| [ ] | [`kapatagan_enclosure_sleeve_window.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/kapatagan_enclosure_sleeve_window.stl) | Kapatagan | `140.00 × 72.80 × 143.00` | `101.8` | White PETG / ASA · 0.20 mm · 25% · Sup: Buildplate only | Rain-gauge sleeve with 76x44 mm front viewing window (glue 78x46x2 mm clear acrylic) |
| [ ] | [`kapatagan_river_eye_dock.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/kapatagan_river_eye_dock.stl) | Kapatagan | `129.07 × 213.00 × 38.00` | `136.4` | White PETG / ASA · 0.20 mm · 30% · Sup: Buildplate only | Side bayonet/bolted dock on 158x90x60 box for River Eye |
| [ ] | [`kapatagan_ilog_ultrasonic_cap.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/kapatagan_ilog_ultrasonic_cap.stl) | Kapatagan | `83.00 × 83.00 × 20.00` | `38.8` | White PETG / ASA · 0.20 mm · 25% · Sup: None | Ø75 mm river tube top cap with Ø22.4 mm AJ-SR04M / JSN-SR04T transducer bore & cable slot |
| [ ] | [`kapatagan_tipping_bucket_prox_MATTE_WHITE.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/kapatagan_tipping_bucket_prox_MATTE_WHITE.stl) | Kapatagan | `100.00 × 27.00 × 68.50` | `8.3` | Matte White PETG / ASA · 0.16 mm · 20% · Sup: None | MUST BE MATTE WHITE (high 940 nm IR reflectivity on rear wings) |
| [ ] | [`kapatagan_orig_funnel.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/kapatagan_orig_funnel.stl) | Kapatagan (orig) | `140.01 × 72.81 × 41.00` | `22.4` | White PETG / ASA · 0.20 mm · 20% · Sup: Buildplate only | 100 mm catchment funnel; keep inner funnel smooth |
| [ ] | [`kapatagan_orig_tipping_bucket_legs.stl`](./01_WHITE_PETG_OR_ASA_STRUCTURAL/kapatagan_orig_tipping_bucket_legs.stl) | Kapatagan (extracted 3MF) | `100.00 × 32.80 × 85.00` | `13.8` | White PETG / ASA · 0.20 mm · 25% · Sup: None | Pivot yoke legs holding M3 stainless axle above scupper |

## Folder 02 — 100% Infill Counterweight (1 STL)

Slice separately with **100% rectilinear infill** so the Weather Station One wind vane reaches neutral aerodynamic balance on its 3x8x4 mm (693ZZ/MR83ZZ) bearings.

| Print | File | Node | Dimensions (L x W x H mm) | Vol (cm^3) | Material / Settings | Notes |
| :---: | :--- | :--- | :---: | :---: | :--- | :--- |
| [ ] | [`bundok_orig_VaneTip_100pct_INFILL.stl`](./02_WHITE_100PCT_INFILL_BALANCE/bundok_orig_VaneTip_100pct_INFILL.stl) | Bundok (CC BY 4.0 orig) | `40.48 × 13.00 × 19.50` | `5.8` | White PETG / ASA · 0.16 mm · 100% (MANDATORY) · Sup: None | Nose counterweight — slice separately at 100% infill so vane balances |

## Folder 03 — Black TPU 95A Lid Gaskets (2 STLs)

Print flat at **25 mm/s**, 100% infill / 3 perimeters, retraction minimal/off for clean IP65 compression beads inside both junction box lids.

| Print | File | Node | Dimensions (L x W x H mm) | Vol (cm^3) | Material / Settings | Notes |
| :---: | :--- | :--- | :---: | :---: | :--- | :--- |
| [ ] | [`junction_box_lid_gasket_tpu_1of2_Bundok.stl`](./03_BLACK_TPU_95A_GASKETS/junction_box_lid_gasket_tpu_1of2_Bundok.stl) | Bundok (1 of 2) | `161.40 × 93.40 × 2.00` | `3.5` | Black TPU 95A · 0.20 mm · 100% / 3 perimeters · Sup: None | IP65 perimeter seal inside 158x90x60 lid groove (slow 25 mm/s) |
| [ ] | [`junction_box_lid_gasket_tpu_2of2_Kapatagan.stl`](./03_BLACK_TPU_95A_GASKETS/junction_box_lid_gasket_tpu_2of2_Kapatagan.stl) | Kapatagan (2 of 2) | `161.40 × 93.40 × 2.00` | `3.5` | Black TPU 95A · 0.20 mm · 100% / 3 perimeters · Sup: None | IP65 perimeter seal inside 158x90x60 lid groove (slow 25 mm/s) |

## Folder 04 — Dark Optical Baffles & Accent PETG (6 STLs)

Dark pigment suppresses stray 940 nm IR scatter inside the tipping-bucket proximity cartridge (`kapatagan_prox_sensor_cartridge.stl`) and shades the ESP32-CAM lens.

| Print | File | Node | Dimensions (L x W x H mm) | Vol (cm^3) | Material / Settings | Notes |
| :---: | :--- | :--- | :---: | :---: | :--- | :--- |
| [ ] | [`kapatagan_prox_sensor_cartridge.stl`](./04_DARK_OR_ACCENT_PETG_PARTS/kapatagan_prox_sensor_cartridge.stl) | Kapatagan | `64.00 × 18.25 × 104.00` | `67.1` | Black / Dark PETG · 0.16 mm · 35% · Sup: None | Dark baffle prevents stray 940 nm crosstalk on 2x TCRT5000 |
| [ ] | [`kapatagan_eye_cam_pod.stl`](./04_DARK_OR_ACCENT_PETG_PARTS/kapatagan_eye_cam_pod.stl) | Kapatagan | `34.00 × 25.50 × 58.00` | `19.8` | Dark Slate / Black PETG · 0.20 mm · 25% · Sup: Buildplate only (sun visor) | ESP32-CAM AI-Thinker weatherproof hood with anti-glare brow |
| [ ] | [`kapatagan_funnel_debris_screen.stl`](./04_DARK_OR_ACCENT_PETG_PARTS/kapatagan_funnel_debris_screen.stl) | Kapatagan | `40.00 × 40.00 × 10.00` | `5.8` | Accent / Dark PETG · 0.20 mm · 30% · Sup: None | Removable insect/leaf mesh insert inside 100 mm rain funnel |
| [ ] | [`kapatagan_nameplate.stl`](./04_DARK_OR_ACCENT_PETG_PARTS/kapatagan_nameplate.stl) | Kapatagan | `76.00 × 18.00 × 3.60` | `4.1` | Accent PETG (color-change top optional) · 0.16 mm · 100% · Sup: None | Raised badge bonded onto enclosure sleeve |
| [ ] | [`bundok_kuryente_side_panel.stl`](./04_DARK_OR_ACCENT_PETG_PARTS/bundok_kuryente_side_panel.stl) | Bundok | `11.00 × 76.00 × 42.00` | `30.4` | Dark Slate / Black PETG · 0.20 mm · 30% · Sup: None | Kuryente 12V AC isolated side plate (Ø12.2 barrel jack, Ø7.2 10k pot, Ø6.2 outage toggle) |
| [ ] | [`bundok_nameplate.stl`](./04_DARK_OR_ACCENT_PETG_PARTS/bundok_nameplate.stl) | Bundok | `76.00 × 18.00 × 3.60` | `4.1` | Accent PETG (color-change top optional) · 0.16 mm · 100% · Sup: None | Raised badge bonded onto climate collar |

## Folder 05 — Two-Color Gray-Code Optical Disc (1 STL + 4 1:1 Templates)

Slice at **0.16 mm layer height** (0.20 mm first layer), 100% infill, matte filaments. Insert filament swap (`M600`) at **Z = 0.80 mm** from **Matte Black** base to **Matte White** embossed tracks. Alternatively, bond the 1:1 laser-printed sticker from `printable_1to1_templates/`.

| Print | File | Node | Dimensions (L x W x H mm) | Vol (cm^3) | Material / Settings | Notes |
| :---: | :--- | :--- | :---: | :---: | :--- | :--- |
| [ ] | [`bundok_gray_code_disc_2color_SWAP_AT_0p8mm.stl`](./05_OPTICAL_DISC_2COLOR_SWAP/bundok_gray_code_disc_2color_SWAP_AT_0p8mm.stl) | Bundok | `70.00 × 70.00 × 1.40` | `4.0` | Matte Black + Matte White PETG · 0.16 mm (0.20 mm base) · 100% · Sup: None | Start BLACK Z=0..0.8 mm -> M600 filament swap -> WHITE embossed Gray sectors |

### 1:1 Optical Encoder Templates (`printable_1to1_templates/`)

Print SVGs/PNGs at **100% scale (no fit-to-page)** on matte adhesive vinyl or matte cardstock:

- [ ] [`gray_code_disc_1to1.svg`](./05_OPTICAL_DISC_2COLOR_SWAP/printable_1to1_templates/gray_code_disc_1to1.svg)
- [ ] [`gray_code_disc_1to1.png`](./05_OPTICAL_DISC_2COLOR_SWAP/printable_1to1_templates/gray_code_disc_1to1.png)
- [ ] [`anemo_8stripe_disc_1to1.svg`](./05_OPTICAL_DISC_2COLOR_SWAP/printable_1to1_templates/anemo_8stripe_disc_1to1.svg)
- [ ] [`anemo_8stripe_disc_1to1.png`](./05_OPTICAL_DISC_2COLOR_SWAP/printable_1to1_templates/anemo_8stripe_disc_1to1.png)

---
*Auto-generated and watertight-verified by [`scripts/compile_3d_print_pack.py`](../scripts/compile_3d_print_pack.py).*
