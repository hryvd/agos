import React from "react";
import {
  ArrowUpRight,
  BrainCircuit,
  Clock,
  Cpu,
  MapPin,
  Network,
  Radio,
  ShieldAlert,
} from "lucide-react";
import { GridScale, WEATHER_SCENARIOS } from "../data/batangasCity";
import { RiskLevel, SimulationState } from "../engine/simulation";

interface DeepLearningViewProps {
  sim: SimulationState;
  onChangeGridScale: (scale: GridScale) => void;
  onInspectBarangayIn3D: (barangayId: string) => void;
}

function riskPill(level: RiskLevel): string {
  switch (level) {
    case "critical":
      return "bg-[#FF4014]/15 text-[#FF4014]";
    case "elevated":
      return "bg-[#ff8a4c]/15 text-[#ff8a4c]";
    case "watch":
      return "bg-white/[0.08] text-[#d4d4d8]";
    default:
      return "bg-[#629e68]/15 text-[#629e68]";
  }
}

export const DeepLearningView: React.FC<DeepLearningViewProps> = ({
  sim,
  onChangeGridScale,
  onInspectBarangayIn3D,
}) => {
  const scenario = WEATHER_SCENARIOS[sim.scenarioId];

  const W = 720;
  const H = 220;
  const padL = 44;
  const padR = 16;
  const padT = 18;
  const padB = 30;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const maxStage = 4.6;

  const toX = (hour: number) => padL + (hour / 6) * plotW;
  const toY = (meters: number) =>
    padT + plotH - (Math.max(0, Math.min(maxStage, meters)) / maxStage) * plotH;

  const predLine = sim.hydrograph
    .map((p, idx) => `${idx === 0 ? "M" : "L"}${toX(p.hour).toFixed(1)},${toY(p.predictedLevelM).toFixed(1)}`)
    .join(" ");

  const upperPts = sim.hydrograph.map(
    (p) => `${toX(p.hour).toFixed(1)},${toY(p.upperBoundM).toFixed(1)}`,
  );
  const lowerPts = [...sim.hydrograph]
    .reverse()
    .map((p) => `${toX(p.hour).toFixed(1)},${toY(p.lowerBoundM).toFixed(1)}`);
  const ciPolygon = `M${upperPts.join(" L")} L${lowerPts.join(" L")} Z`;
  const critY = toY(sim.hydrograph[0]?.criticalLevelM ?? 2.8);
  const curX = toX(sim.hourOffset);

  return (
    <div className="flex-1 overflow-y-auto bg-black text-[#f4f4f6]">
      <div className="max-w-7xl mx-auto px-4 lg:px-8 py-6 space-y-6 hero-rise">
        {/* Top Context Banner */}
        <div className="liquid-lens frame-cross rounded-2xl p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 font-mono-num text-[10px] uppercase tracking-[0.16em] text-[#8a8a93]">
              <span className="w-1.5 h-1.5 rounded-full bg-[#FF4014]" />
              <BrainCircuit className="w-3.5 h-3.5 text-[#FF4014]" />
              <span>02 // BATANGAN-STGNN v3 SPATIAL-TEMPORAL GRAPH ATTENTION</span>
            </div>
            <h1 className="font-display text-xl font-semibold text-[#f4f4f6] mt-1.5">
              City-Wide Grid Effect &amp; Deep Learning Attention Mapping
            </h1>
            <p className="text-xs text-[#8a8a93] mt-1 max-w-3xl">
              Evaluates how dense multi-node sensing eliminates watershed blind spots during{" "}
              <strong className="text-[#f4f4f6]">{scenario.name}</strong> ({scenario.pagasaTag}).
            </p>
          </div>
          <div className="liquid-lens--subtle flex items-center gap-3 shrink-0 px-4 py-2.5 rounded-xl">
            <div className="text-right">
              <div className="micro-label text-[9px] text-[#8a8a93]">Active Telemetry Streams</div>
              <div className="text-base font-semibold text-[#f4f4f6] font-mono-num mt-0.5">
                {sim.gridScaleSummary.activeSensorChannels} ch ·{" "}
                {sim.gridScaleSummary.packetsPerMin}/min
              </div>
            </div>
            <Network className="w-5 h-5 text-[#629e68]" />
          </div>
        </div>

        <div className="section-divider" />

        {/* 1. Grid Scale Effect Multiplier Matrix */}
        <section aria-label="Deployment scale effect">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <h2 className="font-display text-sm font-semibold text-[#f4f4f6]">
              1. Impact of Scaling From 2 Pilot Units to 32 City-Wide Nodes
            </h2>
            <span className="font-mono-num text-[10px] uppercase tracking-wider text-[#8a8a93]">
              Select tier to update ST-GNN Digital Twin bounds
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {sim.scaleComparisonTable.map((row) => {
              const selected = row.scale === sim.gridScale;
              return (
                <button
                  key={row.scale}
                  type="button"
                  onClick={() => onChangeGridScale(row.scale)}
                  className={`text-left p-4 rounded-2xl transition-all cursor-pointer ${
                    selected
                      ? "liquid-lens frame-cross bg-white/[0.06]"
                      : "liquid-lens--subtle liquid-lens--interactive"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-display text-sm font-semibold text-[#f4f4f6]">
                      {row.label}
                    </span>
                    <span
                      className={`px-2.5 py-0.5 rounded-full text-[10px] font-mono-num uppercase tracking-wider ${
                        selected
                          ? "bg-[#FF4014]/20 text-[#FF4014]"
                          : "bg-white/[0.06] text-[#8a8a93]"
                      }`}
                    >
                      {row.scale} Units
                    </span>
                  </div>
                  <p className="text-[11px] text-[#8a8a93] mt-0.5">
                    {row.nodeBreakdown}
                  </p>

                  <div className="mt-3.5 grid grid-cols-2 gap-2.5 text-xs">
                    <div className="liquid-lens--subtle p-2.5 rounded-lg">
                      <div className="micro-label text-[9px] text-[#8a8a93]">Coverage</div>
                      <div className="font-semibold text-[#f4f4f6] font-mono-num mt-0.5">
                        {row.coveragePct}%
                      </div>
                    </div>
                    <div className="liquid-lens--subtle p-2.5 rounded-lg">
                      <div className="micro-label text-[9px] text-[#8a8a93]">Warning Lead</div>
                      <div className="font-semibold text-[#629e68] font-mono-num mt-0.5">
                        +{row.leadTimeMin} min
                      </div>
                    </div>
                    <div className="liquid-lens--subtle p-2.5 rounded-lg">
                      <div className="micro-label text-[9px] text-[#8a8a93]">ST-GNN RMSE</div>
                      <div className="font-semibold text-[#f4f4f6] font-mono-num mt-0.5">
                        ±{row.floodRmseM.toFixed(2)} m
                      </div>
                    </div>
                    <div className="liquid-lens--subtle p-2.5 rounded-lg">
                      <div className="micro-label text-[9px] text-[#8a8a93]">Blind Spots</div>
                      <div
                        className={`font-semibold font-mono-num mt-0.5 ${
                          row.blindSpotCount === 0 ? "text-[#629e68]" : "text-[#FF4014]"
                        }`}
                      >
                        {row.blindSpotCount} brgys
                      </div>
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        <div className="section-divider" />

        {/* 2. 6-Hour Forecast Hydrograph + Edge-to-AI Pipeline */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-8 liquid-lens frame-cross rounded-2xl p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <div>
                <h2 className="font-display text-sm font-semibold text-[#f4f4f6]">
                  Calumpang Bridge 6-Hour Flood Crest Forecast (ST-GNN Confidence Band)
                </h2>
                <p className="text-[11px] text-[#8a8a93] mt-0.5">
                  95% forecast uncertainty narrows from ±0.56 m (2 nodes) to ±0.09 m (32 nodes)
                </p>
              </div>
              <div className="flex items-center gap-3 font-mono-num text-[10px] uppercase tracking-wider text-[#8a8a93]">
                <span className="flex items-center gap-1.5 text-[#f4f4f6]">
                  <span className="w-3 h-0.5 bg-[#f4f4f6] inline-block" />
                  ST-GNN Crest
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-3 h-2 bg-white/15 inline-block" />
                  95% CI ({sim.gridScale}N)
                </span>
                <span className="flex items-center gap-1.5 text-[#FF4014]">
                  <span className="w-3 h-0.5 bg-[#FF4014] inline-block" />
                  Overflow (2.8m)
                </span>
              </div>
            </div>

            <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-52 overflow-visible">
              {[0, 1, 2, 3, 4].map((m) => (
                <g key={m}>
                  <line
                    x1={padL}
                    y1={toY(m)}
                    x2={W - padR}
                    y2={toY(m)}
                    stroke="rgba(244,244,246,0.08)"
                    strokeDasharray="3 3"
                  />
                  <text
                    x={padL - 8}
                    y={toY(m) + 3.5}
                    textAnchor="end"
                    fontSize="10"
                    fill="#8a8a93"
                    className="font-mono-num"
                  >
                    {m.toFixed(1)}m
                  </text>
                </g>
              ))}

              {[0, 1, 2, 3, 4, 5, 6].map((hr) => (
                <text
                  key={hr}
                  x={toX(hr)}
                  y={H - 8}
                  textAnchor="middle"
                  fontSize="10"
                  fill="#8a8a93"
                  className="font-mono-num"
                >
                  +{hr}h
                </text>
              ))}

              {/* Confidence envelope */}
              <path d={ciPolygon} fill="#f4f4f6" fillOpacity="0.12" />

              {/* Critical Overflow line */}
              <line
                x1={padL}
                y1={critY}
                x2={W - padR}
                y2={critY}
                stroke="#FF4014"
                strokeWidth="1.5"
                strokeDasharray="5 4"
              />

              {/* Predicted River Stage Line */}
              <path
                d={predLine}
                fill="none"
                stroke="#f4f4f6"
                strokeWidth="2.5"
                strokeLinecap="round"
                strokeLinejoin="round"
              />

              {/* Current simulation time indicator */}
              <line
                x1={curX}
                y1={padT}
                x2={curX}
                y2={padT + plotH}
                stroke="rgba(244,244,246,0.45)"
                strokeWidth="1.2"
              />
              <circle
                cx={curX}
                cy={toY(
                  sim.hydrograph[Math.min(12, Math.round(sim.hourOffset * 2))]
                    ?.predictedLevelM ?? 1.2,
                )}
                r="4.5"
                fill="#FF4014"
                stroke="#000000"
                strokeWidth="2"
              />
            </svg>
          </div>

          {/* Pipeline Architecture Card */}
          <div className="lg:col-span-4 liquid-lens frame-cross rounded-2xl p-5 flex flex-col justify-between">
            <div>
              <h2 className="font-display text-sm font-semibold text-[#f4f4f6]">
                v3.0 Edge-to-AI Telemetry Pipeline
              </h2>
              <p className="text-[11px] text-[#8a8a93] mt-0.5">
                Physical perfboard/PCB nodes streaming to ST-GNN inference
              </p>

              <div className="mt-4 space-y-2.5 text-xs">
                <PipelineStep
                  icon={<Radio className="w-3.5 h-3.5 text-[#f4f4f6]" />}
                  title={`Edge Sensing (${sim.gridScale} Physical Units)`}
                  desc="38-Pin ESP32 / ESP32-S3 · 7× TCRT5000 IR · Dual BMP280 ΔP · AJ-SR04M / JSN-SR04T · ESP32-CAM"
                />
                <PipelineStep
                  icon={<Clock className="w-3.5 h-3.5 text-[#629e68]" />}
                  title="48-Byte ESP-NOW / LoRa Mesh"
                  desc="1 Hz live event packets during rain/gust spikes; adaptive 60 s Eco mode"
                />
                <PipelineStep
                  icon={<Cpu className="w-3.5 h-3.5 text-[#8a8a93]" />}
                  title="Graph Attention + Temporal Conv"
                  desc="Encodes upland ridge rain lags (+70 min transit) & Batangas Bay tidal backwater"
                />
                <PipelineStep
                  icon={<ShieldAlert className="w-3.5 h-3.5 text-[#FF4014]" />}
                  title="CDRRMO Barangay Dispatch"
                  desc="Ranked attention zones + explainable feature weights + 3D verification"
                />
              </div>
            </div>
          </div>
        </div>

        <div className="section-divider" />

        {/* 3. Explainable Attention Table across all 14 Batangas City Barangays */}
        <section className="liquid-lens frame-cross rounded-2xl overflow-hidden">
          <div className="px-5 py-4 border-b border-white/[0.06] flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-display text-sm font-semibold text-[#f4f4f6]">
                Batangas City Barangay Attention Ranking &amp; Feature Attribution
              </h2>
              <p className="text-[11px] text-[#8a8a93] mt-0.5">
                All 14 monitored zones ordered by ST-GNN risk score · Real-time SHAP breakdown
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3 font-mono-num text-[10px] uppercase tracking-wider text-[#8a8a93]">
              <span className="flex items-center gap-1.5 text-[#f4f4f6]">
                <span className="w-2.5 h-2 bg-[#f4f4f6] inline-block" /> Upland Rain
              </span>
              <span className="flex items-center gap-1.5">
                <span className="w-2.5 h-2 bg-[#8a8a93] inline-block" /> River Rise
              </span>
              <span className="flex items-center gap-1.5 text-[#629e68]">
                <span className="w-2.5 h-2 bg-[#629e68] inline-block" /> BMP280 ΔP
              </span>
              <span className="flex items-center gap-1.5 text-[#FF4014]">
                <span className="w-2.5 h-2 bg-[#FF4014] inline-block" /> Bay Surge
              </span>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-white/[0.06] bg-white/[0.02] font-mono-num text-[10px] font-medium text-[#8a8a93] uppercase tracking-[0.14em]">
                  <th className="py-2.5 px-4">Barangay</th>
                  <th className="py-2.5 px-3">Risk</th>
                  <th className="py-2.5 px-3">Peak Depth</th>
                  <th className="py-2.5 px-3">Lead / Conf</th>
                  <th className="py-2.5 px-3">AI Feature Drivers</th>
                  <th className="py-2.5 px-3">Recommended CDRRMO Action</th>
                  <th className="py-2.5 px-4 text-right">Twin</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.05] text-xs">
                {sim.barangays.map((b, i) => (
                  <tr key={b.zone.id} className="hover:bg-white/[0.03] transition-colors">
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <span className="text-[11px] font-mono-num text-[#5c5c64] w-5">
                          #{i + 1}
                        </span>
                        <div>
                          <div className="font-display font-semibold text-[#f4f4f6] flex items-center gap-1">
                            <MapPin className="w-3 h-3 text-[#5c5c64]" />
                            <span>{b.zone.name}</span>
                          </div>
                          <div className="text-[11px] text-[#8a8a93]">
                            {b.zone.district} · {b.observedByNodes} local nodes
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="py-3 px-3">
                      <span
                        className={`inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-semibold font-mono-num ${riskPill(
                          b.riskLevel,
                        )}`}
                      >
                        {b.riskScore}
                      </span>
                    </td>
                    <td className="py-3 px-3 font-mono-num">
                      <div className="font-semibold text-[#f4f4f6]">
                        {b.predictedPeakDepthM.toFixed(2)} m
                      </div>
                      <div className="text-[10px] text-[#8a8a93]">
                        Now {b.currentDepthM.toFixed(2)} m
                      </div>
                    </td>
                    <td className="py-3 px-3 font-mono-num">
                      <div className="text-[#f4f4f6]">~{b.timeToPeakMin} min</div>
                      <div className="text-[10px] text-[#8a8a93]">
                        Conf {b.confidencePct}%
                      </div>
                    </td>
                    <td className="py-3 px-3 min-w-[170px]">
                      <div className="h-2 w-full rounded-full overflow-hidden flex bg-white/[0.07]">
                        <div
                          style={{ width: `${b.drivers.uplandRainPct}%` }}
                          className="bg-[#f4f4f6]"
                          title={`Upland Rain: ${b.drivers.uplandRainPct}%`}
                        />
                        <div
                          style={{ width: `${b.drivers.riverRisePct}%` }}
                          className="bg-[#8a8a93]"
                          title={`Calumpang Rise: ${b.drivers.riverRisePct}%`}
                        />
                        <div
                          style={{ width: `${b.drivers.pressureDeltaPct}%` }}
                          className="bg-[#629e68]"
                          title={`BMP280 ΔP: ${b.drivers.pressureDeltaPct}%`}
                        />
                        <div
                          style={{ width: `${b.drivers.coastalTideWindPct}%` }}
                          className="bg-[#FF4014]"
                          title={`Bay Wind/Surge: ${b.drivers.coastalTideWindPct}%`}
                        />
                      </div>
                      <div className="mt-1 text-[10px] text-[#8a8a93]">
                        Top: <span className="text-[#f4f4f6] font-medium">{b.primaryDriver}</span>
                      </div>
                    </td>
                    <td className="py-3 px-3 max-w-xs text-[11px] text-[#8a8a93] leading-snug">
                      {b.recommendedAction}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button
                        type="button"
                        onClick={() => onInspectBarangayIn3D(b.zone.id)}
                        className="liquid-lens--subtle liquid-lens--interactive frame-cross inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-[#f4f4f6] font-mono-num text-[10px] uppercase tracking-wider"
                      >
                        <span>3D</span>
                        <ArrowUpRight className="w-3 h-3 text-[#FF4014]" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
};

const PipelineStep: React.FC<{
  icon: React.ReactNode;
  title: string;
  desc: string;
}> = ({ icon, title, desc }) => (
  <div className="liquid-lens--subtle p-2.5 rounded-xl flex items-start gap-2.5">
    <div className="mt-0.5 p-1.5 rounded-lg bg-white/[0.04] shrink-0">
      {icon}
    </div>
    <div>
      <div className="font-display font-semibold text-[#f4f4f6]">{title}</div>
      <div className="text-[11px] text-[#8a8a93] mt-0.5 leading-snug">{desc}</div>
    </div>
  </div>
);
