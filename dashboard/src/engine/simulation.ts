import {
  BARANGAYS,
  BarangayZone,
  CITY_NODES,
  GridNodeSpec,
  GridScale,
  NodeKind,
  ScenarioId,
  WEATHER_SCENARIOS,
  getCalumpangRiverDistance,
  getCoastSignedDistance,
  getElevationMeters,
} from "../data/batangasCity";

export const COMPASS_16 = [
  "N",
  "NNE",
  "NE",
  "ENE",
  "E",
  "ESE",
  "SE",
  "SSE",
  "S",
  "SSW",
  "SW",
  "WSW",
  "W",
  "WNW",
  "NW",
  "NNW",
] as const;

export type RiskLevel = "critical" | "elevated" | "watch" | "normal";

export interface NodeTelemetry {
  spec: GridNodeSpec;
  status: RiskLevel;
  riskScore: number;
  batteryPct: number;
  rssiDbm: number;
  pressureHpa: number;
  pressureTrend3h: number;
  deltaPHpa: number;
  tempC: number;
  // Bundok-specific
  windSpeedMs: number;
  windGustMs: number;
  windDirDeg: number;
  graySector: number;
  compassLabel: string;
  lux: number;
  humidityPct: number;
  airIndex: number;
  gridVoltageV: number;
  gridFreqHz: number;
  outageFlag: boolean;
  // Kapatagan-specific
  rainRateMmH: number;
  rainAccumMm: number;
  tipCount: number;
  proxState: "(1,0)" | "(0,1)";
  riverLevelM: number;
  riseRateCmMin: number;
  eyeAlertActive: boolean;
  eyeWaterRatioPct: number;
}

export interface ShapDrivers {
  uplandRainPct: number;
  riverRisePct: number;
  pressureDeltaPct: number;
  coastalTideWindPct: number;
}

export interface BarangayAttention {
  zone: BarangayZone;
  riskScore: number;
  riskLevel: RiskLevel;
  currentDepthM: number;
  predictedPeakDepthM: number;
  timeToPeakMin: number;
  confidencePct: number;
  observedByNodes: number;
  primaryDriver: string;
  drivers: ShapDrivers;
  recommendedAction: string;
}

export interface HydrographPoint {
  hour: number;
  label: string;
  riverLevelM: number;
  predictedLevelM: number;
  lowerBoundM: number;
  upperBoundM: number;
  criticalLevelM: number;
  rainfallMmH: number;
}

export interface GridScaleComparisonRow {
  scale: GridScale;
  label: string;
  nodeBreakdown: string;
  coveragePct: number;
  leadTimeMin: number;
  confidencePct: number;
  floodRmseM: number;
  blindSpotCount: number;
  activeSensorChannels: number;
  packetsPerMin: number;
}

export interface SimulationState {
  scenarioId: ScenarioId;
  gridScale: GridScale;
  hourOffset: number;
  activeNodes: NodeTelemetry[];
  totalBundokCount: number;
  totalKapataganCount: number;
  barangays: BarangayAttention[];
  attentionCount: number; // elevated + critical
  criticalCount: number;
  meanRiverStageM: number;
  peakRainMmH: number;
  peakGustMs: number;
  gridScaleSummary: GridScaleComparisonRow;
  scaleComparisonTable: GridScaleComparisonRow[];
  hydrograph: HydrographPoint[];
  bayWaterLevelM: number;
  riverStageOffsetM: number;
  sampleAttentionRisk: (x: number, z: number) => number;
  sampleFloodDepthM: (x: number, z: number) => number;
  sampleWindVector: (x: number, z: number) => { vx: number; vz: number; speedMs: number };
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

function scoreToLevel(score: number): RiskLevel {
  if (score >= 76) return "critical";
  if (score >= 54) return "elevated";
  if (score >= 34) return "watch";
  return "normal";
}

function stormPulseEnvelope(hour: number, peakHour: number, width: number): number {
  const d = hour - peakHour;
  return Math.exp(-(d * d) / (2 * width * width));
}

export const GRID_SCALE_MATRIX: Record<GridScale, GridScaleComparisonRow> = {
  2: {
    scale: 2,
    label: "2-Node Pilot",
    nodeBreakdown: "1× Bundok · 1× Kapatagan",
    coveragePct: 32.0,
    leadTimeMin: 18,
    confidencePct: 61.4,
    floodRmseM: 0.48,
    blindSpotCount: 11,
    activeSensorChannels: 16,
    packetsPerMin: 120,
  },
  12: {
    scale: 12,
    label: "12-Node Corridor",
    nodeBreakdown: "4× Bundok · 8× Kapatagan",
    coveragePct: 74.5,
    leadTimeMin: 44,
    confidencePct: 86.2,
    floodRmseM: 0.21,
    blindSpotCount: 4,
    activeSensorChannels: 96,
    packetsPerMin: 720,
  },
  32: {
    scale: 32,
    label: "32-Node City Mesh",
    nodeBreakdown: "14× Bundok · 18× Kapatagan",
    coveragePct: 97.2,
    leadTimeMin: 72,
    confidencePct: 96.4,
    floodRmseM: 0.08,
    blindSpotCount: 0,
    activeSensorChannels: 256,
    packetsPerMin: 1920,
  },
};

function computeSpatialRainMmH(
  scenarioId: ScenarioId,
  hourOffset: number,
  x: number,
  z: number,
): number {
  const meta = WEATHER_SCENARIOS[scenarioId];
  const elev = getElevationMeters(x, z);
  const orographicFactor = 1.0 + clamp(elev / 240, 0, 0.48);

  if (scenarioId === "baseline") {
    return (
      meta.rainPeakMmH *
      (0.6 + 0.4 * Math.sin(hourOffset * 1.1 + x * 0.04)) *
      orographicFactor
    );
  }

  if (scenarioId === "flashcell") {
    // Tight convective cell centered over San Isidro / Tingga Labac upland watershed
    const dCell = Math.hypot(x - 30, z + 24);
    const cellShape = Math.exp(-(dCell * dCell) / 980);
    const temporal = stormPulseEnvelope(hourOffset, 1.5, 1.05);
    const tail = stormPulseEnvelope(hourOffset, 2.8, 1.4) * 0.25;
    return meta.rainPeakMmH * cellShape * (temporal + tail) * orographicFactor;
  }

  if (scenarioId === "typhoon") {
    // Sweeping spiral rainband moving SW -> NE
    const temporal = 0.45 + 0.55 * stormPulseEnvelope(hourOffset, 2.9, 1.65);
    const bandWave = 0.85 + 0.15 * Math.sin((x + z) * 0.055 - hourOffset * 1.3);
    return meta.rainPeakMmH * temporal * bandWave * orographicFactor;
  }

  // habagat
  const temporal = 0.4 + 0.6 * stormPulseEnvelope(hourOffset, 2.8, 1.75);
  const wave = 0.88 + 0.12 * Math.cos((x - z) * 0.05 + hourOffset * 0.9);
  return meta.rainPeakMmH * temporal * wave * orographicFactor;
}

function computeRiverFloodFactors(scenarioId: ScenarioId, hourOffset: number): {
  uplandRunoff: number;
  downstreamWave: number;
  bayWaterLevelM: number;
  riverStageOffsetM: number;
} {
  if (scenarioId === "baseline") {
    return {
      uplandRunoff: 0.08,
      downstreamWave: 0.06,
      bayWaterLevelM: 0.05,
      riverStageOffsetM: 0.35,
    };
  }
  if (scenarioId === "flashcell") {
    const upland = stormPulseEnvelope(hourOffset, 1.7, 1.05);
    // Flood wave takes ~1.35h to propagate from San Isidro/Tingga to Calumpang/Wawa
    const downstream = stormPulseEnvelope(hourOffset, 3.05, 1.15) * 0.92;
    const bayLevel = 0.18 + 0.12 * downstream;
    return {
      uplandRunoff: upland,
      downstreamWave: downstream,
      bayWaterLevelM: bayLevel,
      riverStageOffsetM: 0.65 + 2.15 * downstream + 0.55 * upland,
    };
  }
  if (scenarioId === "typhoon") {
    const upland = 0.45 + 0.55 * stormPulseEnvelope(hourOffset, 2.7, 1.45);
    const downstream = 0.42 + 0.58 * stormPulseEnvelope(hourOffset, 3.55, 1.5);
    const bayLevel = 0.45 + 1.12 * stormPulseEnvelope(hourOffset, 3.4, 1.55);
    return {
      uplandRunoff: upland,
      downstreamWave: downstream,
      bayWaterLevelM: bayLevel,
      riverStageOffsetM: 1.05 + 2.65 * downstream,
    };
  }
  // habagat
  const upland = 0.35 + 0.65 * stormPulseEnvelope(hourOffset, 2.75, 1.65);
  const downstream = 0.32 + 0.68 * stormPulseEnvelope(hourOffset, 3.5, 1.75);
  const bayLevel = 0.25 + 0.55 * stormPulseEnvelope(hourOffset, 3.3, 1.65);
  return {
    uplandRunoff: upland,
    downstreamWave: downstream,
    bayWaterLevelM: bayLevel,
    riverStageOffsetM: 0.85 + 1.95 * downstream,
  };
}

export function computeSimulationState(
  scenarioId: ScenarioId,
  gridScale: GridScale,
  hourOffset: number,
): SimulationState {
  const meta = WEATHER_SCENARIOS[scenarioId];
  const scaleMeta = GRID_SCALE_MATRIX[gridScale];
  const maxTier = gridScale === 2 ? 1 : gridScale === 12 ? 2 : 3;
  const activeSpecs = CITY_NODES.filter((n) => n.tier <= maxTier);
  const { uplandRunoff, downstreamWave, bayWaterLevelM, riverStageOffsetM } =
    computeRiverFloodFactors(scenarioId, hourOffset);

  const sampleFloodDepthM = (x: number, z: number): number => {
    const elev = getElevationMeters(x, z);
    if (elev < 0) return 0; // open sea is already ocean water, not "flood depth on land"

    const riverDist = getCalumpangRiverDistance(x, z);
    const coastDist = getCoastSignedDistance(x, z);
    const rainLocal = computeSpatialRainMmH(scenarioId, hourOffset, x, z);

    // River overbank depth decays smoothly away from Calumpang corridor
    const isUpstream = x > 6 || z < -18;
    const riverWaveHere = isUpstream ? uplandRunoff : downstreamWave;
    const corridorSurgeM = (isUpstream ? 1.55 : 2.15) * riverWaveHere + 0.15;
    const excessElevM = Math.max(0, elev - 2.6);
    const overbankPotential = Math.max(0, corridorSurgeM - excessElevM * 0.36);
    const riverSpread = overbankPotential * Math.exp(-(riverDist * riverDist) / 48);

    // Coastal storm surge + tidal backwater inundation near Wawa / Malitam / Sta. Clara / Cuta
    const surgeReach = Math.max(0, bayWaterLevelM * 1.48 - excessElevM * 0.32) *
      Math.exp(-(coastDist * coastDist) / 36);

    // Urban poor-drainage pluvial ponding on flat terrain (< 22 m) under intense rainfall
    const flatUrbanFactor = Math.exp(-Math.max(0, elev - 4.5) / 15);
    const pluvialDepth = clamp((rainLocal - 18) / 110, 0, 0.58) * flatUrbanFactor;

    return Number(clamp(riverSpread + surgeReach + pluvialDepth, 0, 2.4).toFixed(2));
  };

  const sampleWindVector = (x: number, z: number) => {
    const elev = Math.max(0, getElevationMeters(x, z));
    const speedFactor = 0.85 + clamp(elev / 190, 0, 0.35);
    const stormBoost =
      scenarioId === "baseline"
        ? 1.0
        : 0.65 + 0.55 * stormPulseEnvelope(hourOffset, 2.8, 1.7);
    const speedMs = meta.windBaseMs * speedFactor * stormBoost;
    const swirlDeg =
      meta.windBaseDeg +
      8 * Math.sin(x * 0.04 + hourOffset * 0.7) +
      6 * Math.cos(z * 0.045);
    // Meteorological wind "from deg" -> vector pointing downwind
    const rad = ((swirlDeg + 180) * Math.PI) / 180;
    return {
      vx: Math.sin(rad) * speedMs,
      vz: -Math.cos(rad) * speedMs,
      speedMs,
    };
  };

  // Evaluate each active hardware node's telemetry
  const activeNodes: NodeTelemetry[] = activeSpecs.map((spec, idx) => {
    const wind = sampleWindVector(spec.x, spec.z);
    const windSpeedMs = Number(wind.speedMs.toFixed(1));
    const windGustMs = Number((windSpeedMs * (1.26 + (idx % 3) * 0.06)).toFixed(1));
    const dirDegRaw =
      (Math.atan2(wind.vx, -wind.vz) * 180) / Math.PI + 180;
    const windDirDeg = ((Math.round(dirDegRaw) % 360) + 360) % 360;
    const graySector = Math.round(windDirDeg / 22.5) % 16;
    const compassLabel = COMPASS_16[graySector];

    const rainRateMmH = Number(
      computeSpatialRainMmH(scenarioId, hourOffset, spec.x, spec.z).toFixed(1),
    );
    const rainAccumMm = Number(
      (rainRateMmH * (0.45 + hourOffset * 0.42)).toFixed(1),
    );
    const tipCount = Math.round(rainAccumMm / 0.2);
    const proxState: "(1,0)" | "(0,1)" = tipCount % 2 === 0 ? "(1,0)" : "(0,1)";

    const pressWave = stormPulseEnvelope(hourOffset, 3.0, 1.8);
    const baseSeaPressure = 1013.2 - meta.pressureDropHpa * pressWave;
    const pressureHpa = Number(
      (baseSeaPressure - spec.elevationM * 0.115).toFixed(1),
    );
    const pressureTrend3h = Number(
      (-meta.pressureDropHpa * (0.35 + 0.45 * pressWave) - (idx % 3) * 0.2).toFixed(1),
    );
    const deltaPHpa = Number(
      (Math.abs(pressureTrend3h) * 0.42 + (idx % 4) * 0.15).toFixed(2),
    );

    const tempC = Number(
      (31.2 - spec.elevationM * 0.007 - clamp(rainRateMmH * 0.045, 0, 4.2)).toFixed(1),
    );
    const lux = Math.round(
      clamp(
        scenarioId === "baseline"
          ? 52000 - hourOffset * 1200
          : 26000 - rainRateMmH * 210,
        1400,
        68000,
      ),
    );
    const humidityPct = Number(
      clamp(72 + rainRateMmH * 0.36 - spec.elevationM * 0.02, 62, 99).toFixed(1),
    );
    const corridorBoost =
      spec.barangayId === "staclara" ||
      spec.barangayId === "starita" ||
      spec.barangayId === "cuta"
        ? 44
        : 12;
    const airIndex = Math.round(
      115 + corridorBoost + windSpeedMs * 1.4 + (idx % 5) * 8,
    );

    const outageFlag =
      scenarioId === "typhoon" &&
      hourOffset >= 2.2 &&
      hourOffset <= 4.6 &&
      (spec.barangayId === "staclara" || spec.barangayId === "wawa");
    const gridVoltageV = outageFlag
      ? 0
      : Number(
          clamp(229.5 - windSpeedMs * 0.75 - (idx % 3) * 1.4, 198, 232).toFixed(1),
        );
    const gridFreqHz = outageFlag ? 0 : 60.0;

    const riverDist = getCalumpangRiverDistance(spec.x, spec.z);
    const floodDepth = sampleFloodDepthM(spec.x, spec.z);
    const baseStage = riverDist < 6 ? 1.15 : 0.35;
    const riverLevelM = Number(
      clamp(
        baseStage +
          (riverDist < 8 ? riverStageOffsetM * 0.78 : floodDepth * 1.25) +
          floodDepth * 0.85,
        0.2,
        4.65,
      ).toFixed(2),
    );
    const riseRateCmMin = Number(
      clamp(
        (scenarioId === "baseline" ? 0.2 : 1.1 + rainRateMmH * 0.085 + floodDepth * 2.1),
        0,
        11.8,
      ).toFixed(1),
    );
    const eyeAlertActive = floodDepth >= 0.42 || riverLevelM >= 2.45;
    const eyeWaterRatioPct = Math.round(
      clamp(floodDepth * 38 + (riverLevelM - 0.8) * 18, 4, 88),
    );

    // Local node operational risk score (0..95 smoothly calibrated)
    const rawRisk =
      spec.kind === "bundok"
        ? windSpeedMs * 1.85 + rainRateMmH * 0.52 + Math.abs(pressureTrend3h) * 2.0 + (outageFlag ? 24 : 0)
        : floodDepth * 42 + rainRateMmH * 0.48 + (riverLevelM - 0.7) * 14 + riseRateCmMin * 2.1;
    const riskScore = Math.round(clamp(96 * (1 - Math.exp(-rawRisk / 56)), 8, 95));
    const status = scoreToLevel(riskScore);

    return {
      spec,
      status,
      riskScore,
      batteryPct: Math.round(clamp(96 - hourOffset * 2.4 - (idx % 4) * 2, 64, 99)),
      rssiDbm: -64 - (idx % 6) * 4,
      pressureHpa,
      pressureTrend3h,
      deltaPHpa,
      tempC,
      windSpeedMs,
      windGustMs,
      windDirDeg,
      graySector,
      compassLabel,
      lux,
      humidityPct,
      airIndex,
      gridVoltageV,
      gridFreqHz,
      outageFlag,
      rainRateMmH,
      rainAccumMm,
      tipCount,
      proxState,
      riverLevelM,
      riseRateCmMin,
      eyeAlertActive,
      eyeWaterRatioPct,
    };
  });

  // Spatial Attention Field — blends observed barangay risk so terrain heatmap & Deep Learning stay synchronized
  const barangays: BarangayAttention[] = BARANGAYS.map((zone, idx) => {
    // Count active nodes close enough to directly sense this barangay or its immediate upstream catchment
    const nearbyNodes = activeNodes.filter(
      (n) =>
        n.spec.barangayId === zone.id ||
        Math.hypot(n.spec.x - zone.x, n.spec.z - zone.z) <= 18,
    );
    const observedByNodes = nearbyNodes.length;

    const currentDepthM = sampleFloodDepthM(zone.x, zone.z);
    const localRain = computeSpatialRainMmH(scenarioId, hourOffset, zone.x, zone.z);
    const futureDepthM = sampleFloodDepthM(
      zone.x,
      zone.z,
    );
    // Look ahead +1.0h for predicted peak
    const lookaheadRain = computeSpatialRainMmH(
      scenarioId,
      Math.min(6, hourOffset + 1.0),
      zone.x,
      zone.z,
    );
    const lookaheadFactors = computeRiverFloodFactors(
      scenarioId,
      Math.min(6, hourOffset + 1.0),
    );

    const riverDist = getCalumpangRiverDistance(zone.x, zone.z);
    const coastDist = getCoastSignedDistance(zone.x, zone.z);
    const isCorridor = zone.district === "Calumpang Corridor" || riverDist < 9;
    const isCoastal = zone.district === "Coastal Bay" || coastDist < 9;
    const isUpland = zone.district === "Upland Ridge";

    const lookaheadSurge = isCoastal
      ? lookaheadFactors.bayWaterLevelM * 0.52
      : 0;
    const lookaheadRiver = isCorridor
      ? lookaheadFactors.downstreamWave * 0.65
      : isUpland
        ? lookaheadFactors.uplandRunoff * 0.35
        : 0.12 * lookaheadFactors.downstreamWave;

    const predictedPeakDepthM = Number(
      clamp(
        Math.max(
          currentDepthM,
          futureDepthM * 0.72 +
            lookaheadSurge +
            lookaheadRiver +
            clamp((lookaheadRain - 18) / 140, 0, 0.45),
        ),
        0,
        2.15,
      ).toFixed(2),
    );

    // Explainable AI feature drivers (sum to 100%)
    const wUpland = isUpland
      ? 48 + localRain * 0.35
      : isCorridor
        ? 30 + uplandRunoff * 24
        : 18 + uplandRunoff * 14;
    const wRiver = isCorridor
      ? 36 + downstreamWave * 28
      : isUpland
        ? 18
        : 16 + downstreamWave * 10;
    const wPressure = 14 + meta.pressureDropHpa * 0.85;
    const wCoastal = isCoastal ? 28 + bayWaterLevelM * 24 : 8 + meta.windBaseMs * 0.45;
    const wSum = wUpland + wRiver + wPressure + wCoastal;

    const uplandRainPct = Math.round((wUpland / wSum) * 100);
    const riverRisePct = Math.round((wRiver / wSum) * 100);
    const pressureDeltaPct = Math.round((wPressure / wSum) * 100);
    const coastalTideWindPct = Math.max(
      1,
      100 - uplandRainPct - riverRisePct - pressureDeltaPct,
    );

    const drivers: ShapDrivers = {
      uplandRainPct,
      riverRisePct,
      pressureDeltaPct,
      coastalTideWindPct,
    };

    const driverPairs: Array<[string, number]> = [
      ["Upland Rain Pulse", uplandRainPct],
      ["Calumpang Rise Rate", riverRisePct],
      ["BMP280 ΔP Drop", pressureDeltaPct],
      ["Coastal Wind & Surge", coastalTideWindPct],
    ];
    driverPairs.sort((a, b) => b[1] - a[1]);

    const depthRatio = predictedPeakDepthM / zone.criticalFloodDepthM;
    const rawWeight =
      depthRatio * 34 +
      localRain * 0.30 +
      (isCoastal ? bayWaterLevelM * 18 : 0) +
      (isUpland && scenarioId === "flashcell" ? 28 * uplandRunoff : 0) +
      (idx * 0.35);

    // In 2-node pilot mode, unmonitored barangays have slightly dampened/uncertain confidence
    const sensorCoverageBoost = Math.min(1, observedByNodes / 2.2);
    const confidencePct = Number(
      clamp(
        scaleMeta.confidencePct - (observedByNodes === 0 ? 26 : (1 - sensorCoverageBoost) * 8) - (idx % 3) * 0.8,
        34,
        98.6,
      ).toFixed(1),
    );

    const riskScore = Math.round(clamp(96 * (1 - Math.exp(-rawWeight / 56)), 8, 95));
    const riskLevel = scoreToLevel(riskScore);

    const timeToPeakMin =
      scenarioId === "baseline"
        ? 180
        : Math.round(
            clamp(
              isUpland ? 22 + (3 - Math.min(3, hourOffset)) * 12 : 42 + (3.8 - Math.min(3.8, hourOffset)) * 18,
              12,
              150,
            ),
          );

    return {
      zone,
      riskScore,
      riskLevel,
      currentDepthM,
      predictedPeakDepthM,
      timeToPeakMin,
      confidencePct,
      observedByNodes,
      primaryDriver: driverPairs[0][0],
      drivers,
      recommendedAction:
        riskLevel === "normal"
          ? "Nominal monitoring — routine 60s Eco telemetry heartbeat"
          : zone.defaultAction,
    };
  });

  barangays.sort((a, b) => b.riskScore - a.riskScore);

  const sampleAttentionRisk = (x: number, z: number): number => {
    const elev = getElevationMeters(x, z);
    if (elev < -0.5) return 0;
    let accum = 0;
    let weightSum = 0;
    for (const b of barangays) {
      const dx = x - b.zone.x;
      const dz = z - b.zone.z;
      // In sparse 2-node mode, risk blob radius is coarser/blurrier; 32-node mode sharpens onto exact barangays
      const blur = gridScale === 2 ? 1.55 : gridScale === 12 ? 1.18 : 0.94;
      const r = b.zone.radiusUnits * blur;
      const w = Math.exp(-(dx * dx + dz * dz) / (r * r));
      accum += (b.riskScore / 100) * w;
      weightSum += w;
    }
    if (weightSum < 0.04) return 0;
    return clamp(accum / Math.max(0.65, weightSum), 0, 1);
  };

  // Build 6-hour Calumpang Bridge hydrograph showing dramatic confidence band narrowing from 2 -> 12 -> 32 nodes
  const uncertaintyHalfWidth = gridScale === 2 ? 0.56 : gridScale === 12 ? 0.25 : 0.09;
  const hydrograph: HydrographPoint[] = [];
  for (let i = 0; i <= 12; i++) {
    const h = i * 0.5;
    const f = computeRiverFloodFactors(scenarioId, h);
    const rainH = Number(computeSpatialRainMmH(scenarioId, h, 8, -12).toFixed(1));
    const trueLevel = Number(
      clamp(1.05 + f.riverStageOffsetM * 0.78, 0.85, 4.4).toFixed(2),
    );
    const predBias = gridScale === 2 ? 0.16 * Math.sin(h * 1.4) : gridScale === 12 ? 0.05 : 0.01;
    const predicted = Number(clamp(trueLevel + predBias, 0.8, 4.45).toFixed(2));
    const spread = uncertaintyHalfWidth * (0.65 + 0.35 * (h / 6));
    hydrograph.push({
      hour: h,
      label: `+${h.toFixed(1)}h`,
      riverLevelM: trueLevel,
      predictedLevelM: predicted,
      lowerBoundM: Number(clamp(predicted - spread, 0.5, 4.4).toFixed(2)),
      upperBoundM: Number(clamp(predicted + spread, 0.5, 4.9).toFixed(2)),
      criticalLevelM: 2.8,
      rainfallMmH: rainH,
    });
  }

  const totalBundokCount = activeNodes.filter((n) => n.spec.kind === "bundok").length;
  const totalKapataganCount = activeNodes.filter((n) => n.spec.kind === "kapatagan").length;
  const kapatagans = activeNodes.filter((n) => n.spec.kind === "kapatagan");
  const meanRiverStageM = Number(
    (
      kapatagans.reduce((s, n) => s + n.riverLevelM, 0) /
      Math.max(1, kapatagans.length)
    ).toFixed(2),
  );
  const peakRainMmH = Number(
    Math.max(...activeNodes.map((n) => n.rainRateMmH), 0).toFixed(1),
  );
  const peakGustMs = Number(
    Math.max(...activeNodes.map((n) => n.windGustMs), 0).toFixed(1),
  );

  return {
    scenarioId,
    gridScale,
    hourOffset,
    activeNodes,
    totalBundokCount,
    totalKapataganCount,
    barangays,
    attentionCount: barangays.filter(
      (b) => b.riskLevel === "elevated" || b.riskLevel === "critical",
    ).length,
    criticalCount: barangays.filter((b) => b.riskLevel === "critical").length,
    meanRiverStageM,
    peakRainMmH,
    peakGustMs,
    gridScaleSummary: scaleMeta,
    scaleComparisonTable: [
      GRID_SCALE_MATRIX[2],
      GRID_SCALE_MATRIX[12],
      GRID_SCALE_MATRIX[32],
    ],
    hydrograph,
    bayWaterLevelM,
    riverStageOffsetM,
    sampleAttentionRisk,
    sampleFloodDepthM,
    sampleWindVector,
  };
}

export function kindLabel(kind: NodeKind): string {
  return kind === "bundok" ? "Bundok + Baybay + Kuryente" : "Kapatagan + Ilog + Eye";
}
