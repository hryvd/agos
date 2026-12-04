export type ScenarioId = "habagat" | "typhoon" | "flashcell" | "baseline";
export type GridScale = 2 | 12 | 32;
export type NodeKind = "bundok" | "kapatagan";

export interface GeoCoord {
  lat: number;
  lon: number;
}

export interface ScenePoint {
  x: number;
  z: number;
}

export interface BarangayZone {
  id: string;
  name: string;
  district: "Coastal Bay" | "Calumpang Corridor" | "Urban Core" | "Upland Ridge";
  lat: number;
  lon: number;
  x: number;
  z: number;
  populationExposed: number;
  baseElevationM: number;
  criticalFloodDepthM: number;
  radiusUnits: number;
  defaultAction: string;
}

export interface GridNodeSpec {
  id: string;
  code: string;
  kind: NodeKind;
  name: string;
  barangayId: string;
  barangayName: string;
  roleLabel: string;
  lat: number;
  lon: number;
  x: number;
  z: number;
  elevationM: number;
  tier: 1 | 2 | 3; // 1 = 2-node pilot, 2 = 12-node corridor, 3 = 32-node city mesh
  uplinkTargetId?: string;
}

export interface BuildingMass {
  x: number;
  z: number;
  w: number;
  d: number;
  h: number;
  rotY: number;
  cluster: string;
}

export interface WeatherScenarioMeta {
  id: ScenarioId;
  name: string;
  shortLabel: string;
  pagasaTag: string;
  description: string;
  windBaseDeg: number;
  windBaseMs: number;
  rainPeakMmH: number;
  surgeM: number;
  pressureDropHpa: number;
  isUplandLocalized?: boolean;
}

export const MAP_BOUNDS = {
  latMin: 13.702,
  latMax: 13.822,
  lonMin: 121.022,
  lonMax: 121.132,
  sceneHalfSize: 70, // plane spans -70..+70 (140x140 units, ~1 unit = 90 m)
};

export function latLonToScene(lat: number, lon: number): ScenePoint {
  const u = (lon - MAP_BOUNDS.lonMin) / (MAP_BOUNDS.lonMax - MAP_BOUNDS.lonMin);
  const v = (MAP_BOUNDS.latMax - lat) / (MAP_BOUNDS.latMax - MAP_BOUNDS.latMin);
  return {
    x: (u - 0.5) * 2 * MAP_BOUNDS.sceneHalfSize,
    z: (v - 0.5) * 2 * MAP_BOUNDS.sceneHalfSize,
  };
}

export function sceneToLatLon(x: number, z: number): GeoCoord {
  const u = x / (2 * MAP_BOUNDS.sceneHalfSize) + 0.5;
  const v = z / (2 * MAP_BOUNDS.sceneHalfSize) + 0.5;
  return {
    lat: Number((MAP_BOUNDS.latMax - v * (MAP_BOUNDS.latMax - MAP_BOUNDS.latMin)).toFixed(5)),
    lon: Number((MAP_BOUNDS.lonMin + u * (MAP_BOUNDS.lonMax - MAP_BOUNDS.lonMin)).toFixed(5)),
  };
}

export function sceneToSvgPercent(x: number, z: number): { px: number; py: number } {
  return {
    px: ((x + MAP_BOUNDS.sceneHalfSize) / (2 * MAP_BOUNDS.sceneHalfSize)) * 100,
    py: ((z + MAP_BOUNDS.sceneHalfSize) / (2 * MAP_BOUNDS.sceneHalfSize)) * 100,
  };
}

// Batangas Bay shoreline polyline from NW (Sta. Rita Aplaya) -> Port -> Wawa -> Tabangao -> Pinamucan (South)
const SHORELINE_COORDS: GeoCoord[] = [
  { lat: 13.782, lon: 121.022 },
  { lat: 13.770, lon: 121.033 },
  { lat: 13.760, lon: 121.041 },
  { lat: 13.756, lon: 121.046 }, // Port north basin
  { lat: 13.751, lon: 121.045 }, // Batangas Port piers
  { lat: 13.748, lon: 121.050 },
  { lat: 13.744, lon: 121.056 }, // Wawa / Malitam estuary
  { lat: 13.742, lon: 121.062 }, // Cuta South
  { lat: 13.734, lon: 121.066 }, // Libjo bayfront
  { lat: 13.722, lon: 121.073 }, // Tabangao
  { lat: 13.711, lon: 121.081 }, // Ambulong
  { lat: 13.702, lon: 121.088 }, // Pinamucan south boundary
];

export const SHORELINE_SCENE: ScenePoint[] = SHORELINE_COORDS.map((c) =>
  latLonToScene(c.lat, c.lon),
);

// Main Calumpang River centerline from NE upland catchment down through Poblacion/Pallocan to Wawa/Malitam Bay Mouth
const CALUMPANG_MAIN_COORDS: GeoCoord[] = [
  { lat: 13.816, lon: 121.118 }, // Upper San Isidro / Banaba East
  { lat: 13.802, lon: 121.106 }, // Mahacot / Tingga upstream
  { lat: 13.790, lon: 121.095 }, // Tingga Labac
  { lat: 13.784, lon: 121.082 }, // Sorosoro / Balagtas East
  { lat: 13.774, lon: 121.074 }, // Kumintang Ilaya bend
  { lat: 13.765, lon: 121.071 }, // Kumintang Ibaba
  { lat: 13.758, lon: 121.068 }, // Pallocan West
  { lat: 13.754, lon: 121.064 }, // Calumpang Bridge
  { lat: 13.750, lon: 121.060 }, // Poblacion / Cuta bend
  { lat: 13.746, lon: 121.057 }, // Malitam
  { lat: 13.743, lon: 121.054 }, // Wawa / Calumpang Mouth -> Batangas Bay
];

const NORTH_TRIB_COORDS: GeoCoord[] = [
  { lat: 13.814, lon: 121.064 }, // Balagtas North
  { lat: 13.795, lon: 121.068 }, // Balagtas / Alangilan
  { lat: 13.780, lon: 121.072 }, // Alangilan East
  { lat: 13.774, lon: 121.074 }, // Joins Calumpang
];

const EAST_TRIB_COORDS: GeoCoord[] = [
  { lat: 13.762, lon: 121.124 }, // Bilogo / Mt. Banoy West slope
  { lat: 13.758, lon: 121.102 }, // Gulod Itaas / Sampaga
  { lat: 13.757, lon: 121.082 }, // Gulod Labac
  { lat: 13.758, lon: 121.068 }, // Joins near Pallocan West
];

export const CALUMPANG_MAIN_SCENE: ScenePoint[] = CALUMPANG_MAIN_COORDS.map((c) =>
  latLonToScene(c.lat, c.lon),
);
export const NORTH_TRIB_SCENE: ScenePoint[] = NORTH_TRIB_COORDS.map((c) =>
  latLonToScene(c.lat, c.lon),
);
export const EAST_TRIB_SCENE: ScenePoint[] = EAST_TRIB_COORDS.map((c) =>
  latLonToScene(c.lat, c.lon),
);

function distToSegment(px: number, pz: number, ax: number, az: number, bx: number, bz: number): { d: number; t: number } {
  const vx = bx - ax;
  const vz = bz - az;
  const wx = px - ax;
  const wz = pz - az;
  const lenSq = vx * vx + vz * vz;
  const t = lenSq > 1e-8 ? Math.max(0, Math.min(1, (wx * vx + wz * vz) / lenSq)) : 0;
  const cx = ax + t * vx;
  const cz = az + t * vz;
  return { d: Math.hypot(px - cx, pz - cz), t };
}

function minDistanceToPolyline(x: number, z: number, pts: ScenePoint[]): number {
  let minD = Infinity;
  for (let i = 0; i < pts.length - 1; i++) {
    const res = distToSegment(x, z, pts[i].x, pts[i].z, pts[i + 1].x, pts[i + 1].z);
    if (res.d < minD) minD = res.d;
  }
  return minD;
}

/**
 * Signed distance to Batangas Bay coastline:
 * Positive = inland; Negative = inside Batangas Bay water.
 */
export function getCoastSignedDistance(x: number, z: number): number {
  let bestD = Infinity;
  let bestSign = 1;
  for (let i = 0; i < SHORELINE_SCENE.length - 1; i++) {
    const a = SHORELINE_SCENE[i];
    const b = SHORELINE_SCENE[i + 1];
    const { d } = distToSegment(x, z, a.x, a.z, b.x, b.z);
    if (d < bestD) {
      bestD = d;
      // Shoreline points are ordered NW -> SE; cross product sign distinguishes East (land) vs SW (bay)
      const cross = (b.x - a.x) * (z - a.z) - (b.z - a.z) * (x - a.x);
      bestSign = cross <= 0 ? 1 : -1;
    }
  }
  // Far SW corner guarantee inside Bay
  if (x < -46 && z > 18) return -Math.abs(bestD);
  return bestD * bestSign;
}

export function getCalumpangRiverDistance(x: number, z: number): number {
  return minDistanceToPolyline(x, z, CALUMPANG_MAIN_SCENE);
}

export function getRiverSystemDistance(x: number, z: number): number {
  return Math.min(
    minDistanceToPolyline(x, z, CALUMPANG_MAIN_SCENE),
    minDistanceToPolyline(x, z, NORTH_TRIB_SCENE) * 1.35,
    minDistanceToPolyline(x, z, EAST_TRIB_SCENE) * 1.25,
  );
}

export function getTributaryDistance(x: number, z: number): number {
  return Math.min(
    minDistanceToPolyline(x, z, NORTH_TRIB_SCENE),
    minDistanceToPolyline(x, z, EAST_TRIB_SCENE),
  );
}

/**
 * Smooth Batangas City elevation profile in meters above mean sea level (MSL).
 * Bay drops smoothly to -18 m; dry coastal plain stays >= 3.2 m (never clipped by Bay water);
 * narrow carved Calumpang River channel dips cleanly below 0 m while banks remain dry;
 * NE/E upland watershed & Mt. Banoy foothills rise up to 310 m.
 */
export function getElevationMeters(x: number, z: number): number {
  const coastSigned = getCoastSignedDistance(x, z);
  if (coastSigned < 0) {
    // Bathymetry deepening gradually toward Batangas Bay SW
    return Math.max(-18, coastSigned * 0.72 - 0.8);
  }

  // Dry coastal plain step inland (>= 3.2 m right behind seawall so Bay plane never leaks onto dry land)
  let elev = 3.3 + Math.min(20, coastSigned * 0.44);

  // NE San Isidro / Tingga upland ridge
  const dNE = Math.hypot(x - 42, z + 38);
  elev += 128 * Math.exp(-(dNE * dNE) / 1450);

  // East/SE Mt. Banoy western foothills (Bilogo / Conde / San Jose Sico)
  const dBanoy = Math.hypot(x - 56, z - 24);
  elev += 275 * Math.exp(-(dBanoy * dBanoy) / 1100);

  // Mid-east Gulod Itaas / Mahacot gentle swell
  const dMidE = Math.hypot(x - 24, z - 4);
  elev += 44 * Math.exp(-(dMidE * dMidE) / 680);

  // Gentle positive undulation for realistic topo feel
  elev += 2.2 * (0.5 + 0.5 * Math.sin(x * 0.085) * Math.cos(z * 0.078)) +
    1.2 * (0.5 + 0.5 * Math.sin((x + z) * 0.14));

  // Carve main Calumpang River channel & tributary cuts narrowly inside their banks
  const riverD = getCalumpangRiverDistance(x, z);
  const tribD = getTributaryDistance(x, z);

  // Gentle floodplain terrace flattening while keeping dry banks >= 3.2 m
  elev = Math.max(3.2, elev * (1 - 0.28 * Math.exp(-(riverD * riverD) / 50)));

  // Sharp river channel cut only within channel width (riverD < 2.1, tribD < 1.3)
  const channelCut =
    4.6 * Math.exp(-(riverD * riverD) / 1.45) +
    3.1 * Math.exp(-(tribD * tribD) / 0.85);
  elev -= channelCut;

  return elev;
}

export function elevMetersToSceneY(elevM: number): number {
  if (elevM < 0) {
    return Math.max(-1.6, elevM * 0.08);
  }
  // Compresses tall peaks nonlinearly so city buildings & low relief remain highly readable
  return Math.pow(elevM, 0.74) * 0.13;
}

const RAW_BARANGAYS: Omit<BarangayZone, "x" | "z" | "baseElevationM">[] = [
  {
    id: "wawa",
    name: "Brgy. Wawa",
    district: "Coastal Bay",
    lat: 13.7435,
    lon: 121.0555,
    populationExposed: 7850,
    criticalFloodDepthM: 0.45,
    radiusUnits: 7.5,
    defaultAction: "Pre-stage rescue boats at Wawa mouth; evacuate Zone 1–3 stilt perimeter",
  },
  {
    id: "malitam",
    name: "Brgy. Malitam",
    district: "Coastal Bay",
    lat: 13.7465,
    lon: 121.0528,
    populationExposed: 8640,
    criticalFloodDepthM: 0.45,
    radiusUnits: 7.5,
    defaultAction: "Close Malitam dike floodgates & trigger siren prior to high-tide crest",
  },
  {
    id: "staclara",
    name: "Brgy. Sta. Clara (Port)",
    district: "Coastal Bay",
    lat: 13.7535,
    lon: 121.0465,
    populationExposed: 11200,
    criticalFloodDepthM: 0.55,
    radiusUnits: 8.5,
    defaultAction: "Issue Batangas Port RORO advisory; isolate low-voltage pier feeders",
  },
  {
    id: "cuta",
    name: "Brgy. Cuta",
    district: "Coastal Bay",
    lat: 13.7478,
    lon: 121.0628,
    populationExposed: 12900,
    criticalFloodDepthM: 0.5,
    radiusUnits: 8.5,
    defaultAction: "Activate Cuta riverside sump pumps; clear bridge approach drainage",
  },
  {
    id: "pallocan-w",
    name: "Brgy. Pallocan West",
    district: "Calumpang Corridor",
    lat: 13.7555,
    lon: 121.0715,
    populationExposed: 10450,
    criticalFloodDepthM: 0.5,
    radiusUnits: 9.0,
    defaultAction: "Reroute traffic away from Calumpang Bridge & SM commercial basin",
  },
  {
    id: "poblacion",
    name: "Poblacion (City Core)",
    district: "Urban Core",
    lat: 13.7565,
    lon: 121.0585,
    populationExposed: 18400,
    criticalFloodDepthM: 0.55,
    radiusUnits: 9.5,
    defaultAction: "Raise CDRRMO Plaza alert to Yellow/Red; verify hospital backup mains",
  },
  {
    id: "kumintang-ib",
    name: "Kumintang Ibaba",
    district: "Calumpang Corridor",
    lat: 13.765,
    lon: 121.0665,
    populationExposed: 11600,
    criticalFloodDepthM: 0.65,
    radiusUnits: 9.0,
    defaultAction: "Monitor Capitolio creek outfall backpressure & school shelter readiness",
  },
  {
    id: "kumintang-il",
    name: "Kumintang Ilaya",
    district: "Calumpang Corridor",
    lat: 13.7735,
    lon: 121.0725,
    populationExposed: 10800,
    criticalFloodDepthM: 0.75,
    radiusUnits: 9.0,
    defaultAction: "Track upland Calumpang crest velocity passing Kumintang bend",
  },
  {
    id: "alangilan",
    name: "Brgy. Alangilan",
    district: "Urban Core",
    lat: 13.784,
    lon: 121.0685,
    populationExposed: 16200,
    criticalFloodDepthM: 0.85,
    radiusUnits: 10.5,
    defaultAction: "Inspect National Hwy culvert choke points & university underpasses",
  },
  {
    id: "bolbok",
    name: "Brgy. Bolbok",
    district: "Urban Core",
    lat: 13.766,
    lon: 121.052,
    populationExposed: 14100,
    criticalFloodDepthM: 0.7,
    radiusUnits: 9.5,
    defaultAction: "Monitor Diversion Road sheet runoff and feeder line wind gusts",
  },
  {
    id: "starita",
    name: "Sta. Rita Karsada",
    district: "Coastal Bay",
    lat: 13.771,
    lon: 121.0365,
    populationExposed: 18900,
    criticalFloodDepthM: 0.6,
    radiusUnits: 10.0,
    defaultAction: "Alert coastal Baybay gas/humidity spike & industrial corridor power quality",
  },
  {
    id: "balagtas",
    name: "Brgy. Balagtas",
    district: "Urban Core",
    lat: 13.794,
    lon: 121.061,
    populationExposed: 12400,
    criticalFloodDepthM: 0.95,
    radiusUnits: 10.5,
    defaultAction: "Monitor STAR Tollway northern catchment inflow & debris screen load",
  },
  {
    id: "tingga",
    name: "Brgy. Tingga Labac",
    district: "Upland Ridge",
    lat: 13.789,
    lon: 121.0955,
    populationExposed: 7200,
    criticalFloodDepthM: 0.9,
    radiusUnits: 11.0,
    defaultAction: "Early-warning gate: transmit +70 min upland pulse down Calumpang channel",
  },
  {
    id: "sanisidro",
    name: "San Isidro / Bilogo Ridge",
    district: "Upland Ridge",
    lat: 13.776,
    lon: 121.1145,
    populationExposed: 5600,
    criticalFloodDepthM: 1.0,
    radiusUnits: 12.5,
    defaultAction: "Track Mt. Banoy orographic rainfall burst & BMP280 pressure drop",
  },
];

export const BARANGAYS: BarangayZone[] = RAW_BARANGAYS.map((b) => {
  const pt = latLonToScene(b.lat, b.lon);
  return {
    ...b,
    x: pt.x,
    z: pt.z,
    baseElevationM: Number(getElevationMeters(pt.x, pt.z).toFixed(1)),
  };
});

export const BARANGAY_BY_ID: Record<string, BarangayZone> = Object.fromEntries(
  BARANGAYS.map((b) => [b.id, b]),
);

const RAW_NODES: Omit<GridNodeSpec, "x" | "z" | "elevationM">[] = [
  // Tier 1 (2-Node Pilot — Exact Original Two-Node Proposal Build)
  {
    id: "BG-BUN-01",
    code: "BUN-01",
    kind: "bundok",
    name: "Bundok Pioneer Ridge",
    barangayId: "tingga",
    barangayName: "Brgy. Tingga Labac",
    roleLabel: "Upland Weather · Barometric · Kuryente",
    lat: 13.791,
    lon: 121.094,
    tier: 1,
    uplinkTargetId: "BG-KAP-01",
  },
  {
    id: "BG-KAP-01",
    code: "KAP-01",
    kind: "kapatagan",
    name: "Kapatagan Calumpang Hub",
    barangayId: "poblacion",
    barangayName: "Poblacion (City Core)",
    roleLabel: "River Stage · Rain Bucket · Eye Cam · Gateway",
    lat: 13.754,
    lon: 121.0635,
    tier: 1,
  },

  // Tier 2 (+10 Nodes -> 12-Node Calumpang Corridor Network)
  {
    id: "BG-KAP-02",
    code: "KAP-02",
    kind: "kapatagan",
    name: "Wawa Estuary Gauge",
    barangayId: "wawa",
    barangayName: "Brgy. Wawa",
    roleLabel: "Tidal Backwater · Rain · Eye Cam",
    lat: 13.7438,
    lon: 121.0552,
    tier: 2,
    uplinkTargetId: "BG-KAP-01",
  },
  {
    id: "BG-KAP-03",
    code: "KAP-03",
    kind: "kapatagan",
    name: "Malitam Dike Station",
    barangayId: "malitam",
    barangayName: "Brgy. Malitam",
    roleLabel: "Estuary Stage · Floodgate Eye",
    lat: 13.7468,
    lon: 121.0568,
    tier: 2,
    uplinkTargetId: "BG-KAP-01",
  },
  {
    id: "BG-KAP-04",
    code: "KAP-04",
    kind: "kapatagan",
    name: "Pallocan West Basin",
    barangayId: "pallocan-w",
    barangayName: "Brgy. Pallocan West",
    roleLabel: "Bridge Channel · Urban Rain Bucket",
    lat: 13.7575,
    lon: 121.0688,
    tier: 2,
    uplinkTargetId: "BG-KAP-01",
  },
  {
    id: "BG-KAP-05",
    code: "KAP-05",
    kind: "kapatagan",
    name: "Kumintang Bend Monitor",
    barangayId: "kumintang-il",
    barangayName: "Kumintang Ilaya",
    roleLabel: "Upstream River Velocity · BMP280",
    lat: 13.7735,
    lon: 121.0738,
    tier: 2,
    uplinkTargetId: "BG-KAP-04",
  },
  {
    id: "BG-KAP-06",
    code: "KAP-06",
    kind: "kapatagan",
    name: "Cuta Riverside Sump",
    barangayId: "cuta",
    barangayName: "Brgy. Cuta",
    roleLabel: "South Bank Ultrasonic · Rain",
    lat: 13.7482,
    lon: 121.0618,
    tier: 2,
    uplinkTargetId: "BG-KAP-01",
  },
  {
    id: "BG-BUN-02",
    code: "BUN-02",
    kind: "bundok",
    name: "Sta. Clara Port Sentinel",
    barangayId: "staclara",
    barangayName: "Brgy. Sta. Clara (Port)",
    roleLabel: "Bay Gust Vane · Baybay Humidity · Kuryente",
    lat: 13.753,
    lon: 121.0458,
    tier: 2,
    uplinkTargetId: "BG-KAP-01",
  },
  {
    id: "BG-BUN-03",
    code: "BUN-03",
    kind: "bundok",
    name: "Sta. Rita Baybay Met",
    barangayId: "starita",
    barangayName: "Sta. Rita Karsada",
    roleLabel: "Coastal Wind · MQ135 Air Index · Grid AC",
    lat: 13.7705,
    lon: 121.036,
    tier: 2,
    uplinkTargetId: "BG-BUN-02",
  },
  {
    id: "BG-BUN-04",
    code: "BUN-04",
    kind: "bundok",
    name: "San Isidro Headwater Met",
    barangayId: "sanisidro",
    barangayName: "San Isidro / Bilogo Ridge",
    roleLabel: "Orographic Wind · BMP280 ΔP · Lux",
    lat: 13.798,
    lon: 121.112,
    tier: 2,
    uplinkTargetId: "BG-BUN-01",
  },
  {
    id: "BG-KAP-07",
    code: "KAP-07",
    kind: "kapatagan",
    name: "Tingga Upper Ford",
    barangayId: "tingga",
    barangayName: "Brgy. Tingga Labac",
    roleLabel: "Upper Calumpang Weir · Heavy Rain",
    lat: 13.788,
    lon: 121.0935,
    tier: 2,
    uplinkTargetId: "BG-KAP-05",
  },
  {
    id: "BG-BUN-05",
    code: "BUN-05",
    kind: "bundok",
    name: "Alangilan Tech Canopy",
    barangayId: "alangilan",
    barangayName: "Brgy. Alangilan",
    roleLabel: "Urban Wind Shear · Kuryente Mains",
    lat: 13.7845,
    lon: 121.069,
    tier: 2,
    uplinkTargetId: "BG-KAP-05",
  },

  // Tier 3 (+20 Nodes -> 32-Node Dense Batangas City Mesh)
  {
    id: "BG-BUN-06",
    code: "BUN-06",
    kind: "bundok",
    name: "Mt. Banoy West Foothill",
    barangayId: "sanisidro",
    barangayName: "San Isidro / Bilogo Ridge",
    roleLabel: "Highland Cell Interceptor · BMP280",
    lat: 13.748,
    lon: 121.119,
    tier: 3,
    uplinkTargetId: "BG-KAP-08",
  },
  {
    id: "BG-BUN-07",
    code: "BUN-07",
    kind: "bundok",
    name: "Bilogo Saddle Repeater",
    barangayId: "sanisidro",
    barangayName: "San Isidro / Bilogo Ridge",
    roleLabel: "Ridge Wind · Barometric Reference",
    lat: 13.768,
    lon: 121.12,
    tier: 3,
    uplinkTargetId: "BG-BUN-04",
  },
  {
    id: "BG-BUN-08",
    code: "BUN-08",
    kind: "bundok",
    name: "Balagtas Tollway Mast",
    barangayId: "balagtas",
    barangayName: "Brgy. Balagtas",
    roleLabel: "North Breeze & Power Grid Sensor",
    lat: 13.798,
    lon: 121.059,
    tier: 3,
    uplinkTargetId: "BG-BUN-05",
  },
  {
    id: "BG-BUN-09",
    code: "BUN-09",
    kind: "bundok",
    name: "Bolbok Diversion Feeder",
    barangayId: "bolbok",
    barangayName: "Brgy. Bolbok",
    roleLabel: "Urban Substation Kuryente · Wind",
    lat: 13.7675,
    lon: 121.0495,
    tier: 3,
    uplinkTargetId: "BG-KAP-09",
  },
  {
    id: "BG-BUN-10",
    code: "BUN-10",
    kind: "bundok",
    name: "Capitolio Barometer Reference",
    barangayId: "kumintang-ib",
    barangayName: "Kumintang Ibaba",
    roleLabel: "Zero-Drift BMP280 Base · Kuryente",
    lat: 13.7655,
    lon: 121.0615,
    tier: 3,
    uplinkTargetId: "BG-KAP-01",
  },
  {
    id: "BG-BUN-11",
    code: "BUN-11",
    kind: "bundok",
    name: "Gulod Itaas Crest",
    barangayId: "pallocan-w",
    barangayName: "Brgy. Pallocan West",
    roleLabel: "Mid-City Gust & Air Quality",
    lat: 13.7615,
    lon: 121.0875,
    tier: 3,
    uplinkTargetId: "BG-KAP-04",
  },
  {
    id: "BG-BUN-12",
    code: "BUN-12",
    kind: "bundok",
    name: "Libjo Headland Wind",
    barangayId: "cuta",
    barangayName: "Brgy. Cuta",
    roleLabel: "South Bay Crosswind & Baybay",
    lat: 13.736,
    lon: 121.069,
    tier: 3,
    uplinkTargetId: "BG-KAP-10",
  },
  {
    id: "BG-BUN-13",
    code: "BUN-13",
    kind: "bundok",
    name: "Tabangao Refinery Corridor",
    barangayId: "cuta",
    barangayName: "Brgy. Cuta",
    roleLabel: "MQ135 Air Plume · Coastal Wind",
    lat: 13.722,
    lon: 121.077,
    tier: 3,
    uplinkTargetId: "BG-BUN-12",
  },
  {
    id: "BG-BUN-14",
    code: "BUN-14",
    kind: "bundok",
    name: "Sorosoro Ilaya Uplands",
    barangayId: "tingga",
    barangayName: "Brgy. Tingga Labac",
    roleLabel: "North Watershed Met & Lux",
    lat: 13.809,
    lon: 121.083,
    tier: 3,
    uplinkTargetId: "BG-BUN-01",
  },
  {
    id: "BG-KAP-08",
    code: "KAP-08",
    kind: "kapatagan",
    name: "East Tributary Confluence",
    barangayId: "pallocan-w",
    barangayName: "Brgy. Pallocan West",
    roleLabel: "Gulod Creek Stage · Tipping Bucket",
    lat: 13.757,
    lon: 121.0815,
    tier: 3,
    uplinkTargetId: "BG-KAP-04",
  },
  {
    id: "BG-KAP-09",
    code: "KAP-09",
    kind: "kapatagan",
    name: "Bolbok Drainage Basin",
    barangayId: "bolbok",
    barangayName: "Brgy. Bolbok",
    roleLabel: "Retention Outfall · Eye Cam",
    lat: 13.762,
    lon: 121.0535,
    tier: 3,
    uplinkTargetId: "BG-KAP-01",
  },
  {
    id: "BG-KAP-10",
    code: "KAP-10",
    kind: "kapatagan",
    name: "Libjo Coastal Outfall",
    barangayId: "cuta",
    barangayName: "Brgy. Cuta",
    roleLabel: "South Bay Surge Ultrasonic",
    lat: 13.739,
    lon: 121.0645,
    tier: 3,
    uplinkTargetId: "BG-KAP-06",
  },
  {
    id: "BG-KAP-11",
    code: "KAP-11",
    kind: "kapatagan",
    name: "Sta. Clara Terminal Drain",
    barangayId: "staclara",
    barangayName: "Brgy. Sta. Clara (Port)",
    roleLabel: "Port Apron Sheet-Flood · Rain",
    lat: 13.7555,
    lon: 121.0475,
    tier: 3,
    uplinkTargetId: "BG-KAP-03",
  },
  {
    id: "BG-KAP-12",
    code: "KAP-12",
    kind: "kapatagan",
    name: "Sta. Rita Shoreline Gauge",
    barangayId: "starita",
    barangayName: "Sta. Rita Karsada",
    roleLabel: "NW Coast Storm Surge & Rain",
    lat: 13.7675,
    lon: 121.0365,
    tier: 3,
    uplinkTargetId: "BG-KAP-11",
  },
  {
    id: "BG-KAP-13",
    code: "KAP-13",
    kind: "kapatagan",
    name: "Kumintang Ibaba Creek",
    barangayId: "kumintang-ib",
    barangayName: "Kumintang Ibaba",
    roleLabel: "Storm Drain Head · Eye Cam",
    lat: 13.7652,
    lon: 121.069,
    tier: 3,
    uplinkTargetId: "BG-KAP-04",
  },
  {
    id: "BG-KAP-14",
    code: "KAP-14",
    kind: "kapatagan",
    name: "Alangilan Underpass Sump",
    barangayId: "alangilan",
    barangayName: "Brgy. Alangilan",
    roleLabel: "North Trib Ultrasonic · Rain",
    lat: 13.7825,
    lon: 121.0715,
    tier: 3,
    uplinkTargetId: "BG-KAP-05",
  },
  {
    id: "BG-KAP-15",
    code: "KAP-15",
    kind: "kapatagan",
    name: "Balagtas Creek Weir",
    barangayId: "balagtas",
    barangayName: "Brgy. Balagtas",
    roleLabel: "North Catchment Rain & Flow",
    lat: 13.7945,
    lon: 121.067,
    tier: 3,
    uplinkTargetId: "BG-KAP-14",
  },
  {
    id: "BG-KAP-16",
    code: "KAP-16",
    kind: "kapatagan",
    name: "Banaba East Headwater",
    barangayId: "sanisidro",
    barangayName: "San Isidro / Bilogo Ridge",
    roleLabel: "Early-Warning Upland Bucket",
    lat: 13.812,
    lon: 121.114,
    tier: 3,
    uplinkTargetId: "BG-KAP-07",
  },
  {
    id: "BG-KAP-17",
    code: "KAP-17",
    kind: "kapatagan",
    name: "Poblacion Plaza Sensor",
    barangayId: "poblacion",
    barangayName: "Poblacion (City Core)",
    roleLabel: "Market Street Floodwater Ultrasonic",
    lat: 13.758,
    lon: 121.057,
    tier: 3,
    uplinkTargetId: "BG-KAP-01",
  },
  {
    id: "BG-KAP-18",
    code: "KAP-18",
    kind: "kapatagan",
    name: "Mahacot Silangan Gauge",
    barangayId: "sanisidro",
    barangayName: "San Isidro / Bilogo Ridge",
    roleLabel: "East Valley Rain & Tributary Stage",
    lat: 13.7605,
    lon: 121.1045,
    tier: 3,
    uplinkTargetId: "BG-KAP-08",
  },
];

function isDryNodeSpot(x: number, z: number): boolean {
  return (
    getCoastSignedDistance(x, z) >= 1.8 &&
    getCalumpangRiverDistance(x, z) >= 2.2 &&
    getTributaryDistance(x, z) >= 1.6 &&
    getElevationMeters(x, z) >= 2.9
  );
}

function snapNodeToDryBank(x0: number, z0: number): ScenePoint {
  if (isDryNodeSpot(x0, z0)) return { x: x0, z: z0 };
  for (let r = 0.6; r <= 7.5; r += 0.6) {
    for (let k = 0; k < 16; k++) {
      const a = (k / 16) * Math.PI * 2;
      const cx = x0 + Math.cos(a) * r;
      const cz = z0 + Math.sin(a) * r;
      if (isDryNodeSpot(cx, cz)) return { x: cx, z: cz };
    }
  }
  return { x: x0, z: z0 };
}

export const CITY_NODES: GridNodeSpec[] = RAW_NODES.map((n) => {
  const rawPt = latLonToScene(n.lat, n.lon);
  const dryPt = snapNodeToDryBank(rawPt.x, rawPt.z);
  const geo = sceneToLatLon(dryPt.x, dryPt.z);
  return {
    ...n,
    lat: geo.lat,
    lon: geo.lon,
    x: dryPt.x,
    z: dryPt.z,
    elevationM: Number(Math.max(3.0, getElevationMeters(dryPt.x, dryPt.z)).toFixed(1)),
  };
});

export const WEATHER_SCENARIOS: Record<ScenarioId, WeatherScenarioMeta> = {
  habagat: {
    id: "habagat",
    name: "Southwest Habagat Monsoon Surge",
    shortLabel: "Habagat Surge",
    pagasaTag: "PAGASA Orange Rainfall · High Tide",
    description:
      "Sustained SW monsoon gusts push Batangas Bay tide inward while upland rainfall swells Calumpang River downstream.",
    windBaseDeg: 228,
    windBaseMs: 11.4,
    rainPeakMmH: 52,
    surgeM: 0.72,
    pressureDropHpa: 9.5,
  },
  typhoon: {
    id: "typhoon",
    name: "Typhoon Signal #3 (Batangas Bay)",
    shortLabel: "Typhoon Signal #3",
    pagasaTag: "TCWS #3 · Storm Surge Warning",
    description:
      "Severe spiral rainbands over the whole watershed combined with rapid BMP280 pressure fall and coastal storm surge.",
    windBaseDeg: 205,
    windBaseMs: 24.5,
    rainPeakMmH: 94,
    surgeM: 1.48,
    pressureDropHpa: 22.0,
  },
  flashcell: {
    id: "flashcell",
    name: "Localized Upland Flash Cell",
    shortLabel: "Upland Flash Cell",
    pagasaTag: "Upland Thunderstorm · +70m Lead Demo",
    description:
      "Convective downpour hits San Isidro & Tingga ridges while Poblacion stays dry — demonstrating Bundok/Kapatagan early warning before downstream arrival.",
    windBaseDeg: 68,
    windBaseMs: 8.6,
    rainPeakMmH: 76,
    surgeM: 0.18,
    pressureDropHpa: 6.2,
    isUplandLocalized: true,
  },
  baseline: {
    id: "baseline",
    name: "Fair Trade-Wind Operations",
    shortLabel: "Normal Monsoon",
    pagasaTag: "Normal Ops · Eco Telemetry",
    description:
      "Calm Batangas City trade winds, clear river drainage, and continuous multi-node BMP280 drift cross-validation.",
    windBaseDeg: 78,
    windBaseMs: 3.4,
    rainPeakMmH: 1.8,
    surgeM: 0.05,
    pressureDropHpa: 0.8,
  },
};

function seededHash(i: number): number {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453123;
  return x - Math.floor(x);
}

function isDryBuildingFootprint(x: number, z: number, w: number, d: number): boolean {
  const hw = w * 0.72;
  const hd = d * 0.72;
  const checkPts: Array<[number, number]> = [
    [x, z],
    [x - hw, z - hd],
    [x + hw, z - hd],
    [x - hw, z + hd],
    [x + hw, z + hd],
  ];
  return checkPts.every(
    ([px, pz]) =>
      getCoastSignedDistance(px, pz) >= 2.2 &&
      getCalumpangRiverDistance(px, pz) >= 2.8 &&
      getTributaryDistance(px, pz) >= 1.9 &&
      getElevationMeters(px, pz) >= 3.0,
  );
}

/** Deterministic urban building footprints placed cleanly on dry urban terrain outside Calumpang riverbed & Bay. */
export const CITY_BUILDINGS: BuildingMass[] = (() => {
  const specs: Array<{ cluster: string; cx: number; cz: number; count: number; spreadX: number; spreadZ: number; minH: number; maxH: number }> = [
    { cluster: "Poblacion", cx: -24.5, cz: 4.5, count: 52, spreadX: 9.5, spreadZ: 7.5, minH: 0.45, maxH: 1.45 },
    { cluster: "Batangas Port", cx: -35.5, cz: 6.5, count: 28, spreadX: 4.5, spreadZ: 6.0, minH: 0.42, maxH: 1.15 },
    { cluster: "Pallocan West", cx: -6.5, cz: 7.5, count: 36, spreadX: 9.0, spreadZ: 6.5, minH: 0.55, maxH: 1.75 },
    { cluster: "Kumintang", cx: -11.5, cz: -5.5, count: 38, spreadX: 9.0, spreadZ: 9.5, minH: 0.45, maxH: 1.35 },
    { cluster: "Alangilan", cx: -10.5, cz: -25.0, count: 38, spreadX: 10.5, spreadZ: 10.5, minH: 0.45, maxH: 1.4 },
    { cluster: "Bolbok", cx: -32.5, cz: -5.0, count: 30, spreadX: 8.0, spreadZ: 7.5, minH: 0.35, maxH: 0.95 },
    { cluster: "Cuta & Wawa", cx: -16.0, cz: 17.0, count: 28, spreadX: 7.0, spreadZ: 5.0, minH: 0.34, maxH: 0.88 },
    { cluster: "Sta. Rita", cx: -47.5, cz: -12.0, count: 26, spreadX: 6.5, spreadZ: 6.5, minH: 0.38, maxH: 1.05 },
    { cluster: "Balagtas", cx: -21.5, cz: -35.0, count: 22, spreadX: 8.5, spreadZ: 7.5, minH: 0.36, maxH: 0.9 },
  ];

  const out: BuildingMass[] = [];
  let idx = 1;
  for (const c of specs) {
    for (let i = 0; i < c.count; i++) {
      const rx = (seededHash(idx++) - 0.5) * 2 * c.spreadX;
      const rz = (seededHash(idx++) - 0.5) * 2 * c.spreadZ;
      const x = c.cx + rx;
      const z = c.cz + rz;
      const w = 0.75 + seededHash(idx++) * 1.45;
      const d = 0.75 + seededHash(idx++) * 1.45;
      const h = c.minH + seededHash(idx++) * (c.maxH - c.minH);
      const rotY = (seededHash(idx++) - 0.5) * 0.45;
      if (!isDryBuildingFootprint(x, z, w, d)) continue;
      out.push({ x, z, w, d, h, rotY, cluster: c.cluster });
    }
  }
  return out;
})();
