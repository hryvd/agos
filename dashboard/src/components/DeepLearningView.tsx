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
      return "bg-rose-50 text-rose-700 border-rose-200";
    case "elevated":
      return "bg-amber-50 text-amber-800 border-amber-200";
    case "watch":
      return "bg-sky-50 text-sky-700 border-sky-200";
    default:
      return "bg-teal-50 text-teal-800 border-teal-200";
  }
}

export const DeepLearningView: React.FC<DeepLearningViewProps> = ({
  sim,
  onChangeGridScale,
  onInspectBarangayIn3D,
}) => {
  const scenario = WEATHER_SCENARIOS[sim.scenarioId];

  // Clean SVG hydrograph dimensions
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
    <div className="flex-1 overflow-y-auto bg-[#F4F6F9]">
      <div className="max-w-7xl mx-auto px-4 lg:px-8 py-6 space-y-6">
        {/* Top Context Banner */}
        <div className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-xs font-medium text-teal-700">
              <BrainCircuit className="w-4 h-4" />
              <span>Batangan-STGNN v3 · Spatial-Temporal Graph Neural Network</span>
            </div>
            <h1 className="text-xl font-semibold text-slate-900 mt-1">
              City-Wide Grid Effect &amp; Deep Learning Attention Mapping
            </h1>
            <p className="text-xs text-slate-600 mt-1 max-w-3xl">
              Compare how deploying densely across Batangas City eliminates blind spots during{" "}
              <strong className="text-slate-800">{scenario.name}</strong> ({scenario.pagasaTag}).
            </p>
          </div>
          <div className="flex items-center gap-3 shrink-0 bg-slate-50 px-3.5 py-2.5 rounded-xl border border-slate-200/80">
            <div className="text-right">
              <div className="text-[11px] text-slate-500">Active Input Streams</div>
              <div className="text-base font-semibold text-slate-900 font-mono-num">
                {sim.gridScaleSummary.activeSensorChannels} channels ·{" "}
                {sim.gridScaleSummary.packetsPerMin}/min
              </div>
            </div>
            <Network className="w-5 h-5 text-teal-700" />
          </div>
        </div>

        {/* 1. Grid Scale Effect Multiplier Matrix */}
        <section aria-label="Deployment scale effect">
          <div className="flex items-center justify-between mb-2.5">
            <h2 className="text-sm font-semibold text-slate-900">
              1. Impact of Scaling From 2 Pilot Units to 32 City-Wide Nodes
            </h2>
            <span className="text-xs text-slate-500">
              Click a deployment tier to update the live Digital Twin &amp; confidence bounds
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
                  className={`text-left p-4 rounded-2xl border transition-all cursor-pointer ${
                    selected
                      ? "bg-white border-teal-700 ring-2 ring-teal-700/15 shadow-xs"
                      : "bg-white/85 border-slate-200 hover:border-slate-300"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-slate-900">
                      {row.label}
                    </span>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[11px] font-medium font-mono-num ${
                        selected
                          ? "bg-teal-700 text-white"
                          : "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {row.scale} Units
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-500 mt-0.5">
                    {row.nodeBreakdown}
                  </p>

                  <div className="mt-3.5 grid grid-cols-2 gap-2.5 text-xs">
                    <div className="p-2 rounded-lg bg-slate-50 border border-slate-100">
                      <div className="text-[10px] text-slate-500">City Coverage</div>
                      <div className="font-semibold text-slate-900 font-mono-num mt-0.5">
                        {row.coveragePct}%
                      </div>
                    </div>
                    <div className="p-2 rounded-lg bg-slate-50 border border-slate-100">
                      <div className="text-[10px] text-slate-500">Warning Lead</div>
                      <div className="font-semibold text-teal-800 font-mono-num mt-0.5">
                        +{row.leadTimeMin} min
                      </div>
                    </div>
                    <div className="p-2 rounded-lg bg-slate-50 border border-slate-100">
                      <div className="text-[10px] text-slate-500">ST-GNN RMSE</div>
                      <div className="font-semibold text-slate-900 font-mono-num mt-0.5">
                        ±{row.floodRmseM.toFixed(2)} m
                      </div>
                    </div>
                    <div className="p-2 rounded-lg bg-slate-50 border border-slate-100">
                      <div className="text-[10px] text-slate-500">Blind Spots</div>
                      <div
                        className={`font-semibold font-mono-num mt-0.5 ${
                          row.blindSpotCount === 0
                            ? "text-teal-700"
                            : "text-amber-700"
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

        {/* 2. 6-Hour Forecast Hydrograph + Edge-to-AI Pipeline */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-8 bg-white rounded-2xl border border-slate-200 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <div>
                <h2 className="text-sm font-semibold text-slate-900">
                  Calumpang Bridge 6-Hour Flood Crest Forecast (ST-GNN Confidence Band)
                </h2>
                <p className="text-[11px] text-slate-500 mt-0.5">
                  Shaded 95% forecast uncertainty narrows from ±0.56 m (2 nodes) to ±0.09 m (32 nodes)
                </p>
              </div>
              <div className="flex items-center gap-3 text-[11px] text-slate-600">
                <span className="flex items-center gap-1.5">
                  <span className="w-3 h-0.5 bg-teal-700 inline-block" />
                  ST-GNN Crest
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-3 h-2 bg-teal-600/20 rounded-xs inline-block" />
                  95% CI ({sim.gridScale} nodes)
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-3 h-0.5 bg-rose-600 inline-block border-t border-dashed" />
                  Overflow (2.8m)
                </span>
              </div>
            </div>

            <svg viewBox={`0 0 ${W} ${H}`} className="w-full h-52 overflow-visible">
              {/* Grid Y ticks */}
              {[0, 1, 2, 3, 4].map((m) => (
                <g key={m}>
                  <line
                    x1={padL}
                    y1={toY(m)}
                    x2={W - padR}
                    y2={toY(m)}
                    stroke="#E2E8F0"
                    strokeDasharray="3 3"
                  />
                  <text
                    x={padL - 8}
                    y={toY(m) + 3.5}
                    textAnchor="end"
                    fontSize="10"
                    fill="#64748B"
                    className="font-mono-num"
                  >
                    {m.toFixed(1)}m
                  </text>
                </g>
              ))}

              {/* X hour ticks */}
              {[0, 1, 2, 3, 4, 5, 6].map((hr) => (
                <text
                  key={hr}
                  x={toX(hr)}
                  y={H - 8}
                  textAnchor="middle"
                  fontSize="10"
                  fill="#64748B"
                  className="font-mono-num"
                >
                  +{hr}h
                </text>
              ))}

              {/* Confidence envelope */}
              <path d={ciPolygon} fill="#0F766E" fillOpacity="0.16" />

              {/* Critical Overflow line */}
              <line
                x1={padL}
                y1={critY}
                x2={W - padR}
                y2={critY}
                stroke="#E11D48"
                strokeWidth="1.5"
                strokeDasharray="5 4"
              />

              {/* Predicted River Stage Line */}
              <path
                d={predLine}
                fill="none"
                stroke="#0F766E"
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
                stroke="#0F172A"
                strokeWidth="1.2"
                strokeOpacity="0.45"
              />
              <circle
                cx={curX}
                cy={toY(
                  sim.hydrograph[Math.min(12, Math.round(sim.hourOffset * 2))]
                    ?.predictedLevelM ?? 1.2,
                )}
                r="4.5"
                fill="#0F766E"
                stroke="#FFFFFF"
                strokeWidth="2"
              />
            </svg>
          </div>

          {/* Pipeline Architecture Card */}
          <div className="lg:col-span-4 bg-white rounded-2xl border border-slate-200 p-5 flex flex-col justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                v3.0 Edge-to-AI Telemetry Pipeline
              </h2>
              <p className="text-[11px] text-slate-500 mt-0.5">
                How distributed physical sensors feed deep learning inference
              </p>

              <div className="mt-4 space-y-2.5 text-xs">
                <PipelineStep
                  icon={<Radio className="w-3.5 h-3.5 text-blue-600" />}
                  title={`Edge Sensing (${sim.gridScale} Physical Nodes)`}
                  desc="7× TCRT5000 IR prox · Dual Bosch BMP280 ΔP · JSN-SR04T ultrasonic · ESP32-CAM"
                />
                <PipelineStep
                  icon={<Clock className="w-3.5 h-3.5 text-teal-700" />}
                  title="48-Byte ESP-NOW / LoRa Mesh"
                  desc="1 Hz live event packets during rain/gust spikes; adaptive 60 s Eco mode"
                />
                <PipelineStep
                  icon={<Cpu className="w-3.5 h-3.5 text-slate-700" />}
                  title="Graph Attention + Temporal Conv"
                  desc="Encodes upland ridge rain lags (+70 min transit) & Batangas Bay tidal backwater"
                />
                <PipelineStep
                  icon={<ShieldAlert className="w-3.5 h-3.5 text-rose-600" />}
                  title="CDRRMO Barangay Dispatch"
                  desc="Ranked attention zones + explainable feature weights + 3D verification"
                />
              </div>
            </div>
          </div>
        </div>

        {/* 3. Explainable Attention Table across all 14 Batangas City Barangays */}
        <section className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-100 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                Batangas City Barangay Attention Ranking &amp; Feature Attribution
              </h2>
              <p className="text-[11px] text-slate-500 mt-0.5">
                All 14 monitored zones ordered by ST-GNN risk score · Real-time SHAP factor breakdown
              </p>
            </div>
            <div className="flex items-center gap-3 text-[11px] text-slate-600">
              <span className="flex items-center gap-1">
                <span className="w-2.5 h-2.5 rounded-xs bg-teal-600 inline-block" /> Upland Rain
              </span>
              <span className="flex items-center gap-1">
                <span className="w-2.5 h-2.5 rounded-xs bg-sky-500 inline-block" /> River Rise
              </span>
              <span className="flex items-center gap-1">
                <span className="w-2.5 h-2.5 rounded-xs bg-amber-500 inline-block" /> BMP280 ΔP
              </span>
              <span className="flex items-center gap-1">
                <span className="w-2.5 h-2.5 rounded-xs bg-rose-500 inline-block" /> Bay Surge
              </span>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50/70 text-[11px] font-medium text-slate-500 uppercase tracking-wider">
                  <th className="py-2.5 px-4">Barangay</th>
                  <th className="py-2.5 px-3">Risk</th>
                  <th className="py-2.5 px-3">Peak Depth</th>
                  <th className="py-2.5 px-3">Lead / Conf</th>
                  <th className="py-2.5 px-3">AI Feature Drivers</th>
                  <th className="py-2.5 px-3">Recommended CDRRMO Action</th>
                  <th className="py-2.5 px-4 text-right">Twin</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-xs">
                {sim.barangays.map((b, i) => (
                  <tr key={b.zone.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <span className="text-[11px] font-mono-num text-slate-400 w-5">
                          #{i + 1}
                        </span>
                        <div>
                          <div className="font-semibold text-slate-900 flex items-center gap-1">
                            <MapPin className="w-3 h-3 text-slate-400" />
                            <span>{b.zone.name}</span>
                          </div>
                          <div className="text-[11px] text-slate-500">
                            {b.zone.district} · {b.observedByNodes} local nodes
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="py-3 px-3">
                      <span
                        className={`inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-semibold border font-mono-num ${riskPill(
                          b.riskLevel,
                        )}`}
                      >
                        {b.riskScore}
                      </span>
                    </td>
                    <td className="py-3 px-3 font-mono-num">
                      <div className="font-semibold text-slate-900">
                        {b.predictedPeakDepthM.toFixed(2)} m
                      </div>
                      <div className="text-[10px] text-slate-500">
                        Now {b.currentDepthM.toFixed(2)} m
                      </div>
                    </td>
                    <td className="py-3 px-3 font-mono-num">
                      <div className="text-slate-900">~{b.timeToPeakMin} min</div>
                      <div className="text-[10px] text-slate-500">
                        Conf {b.confidencePct}%
                      </div>
                    </td>
                    <td className="py-3 px-3 min-w-[170px]">
                      <div className="h-2.5 w-full rounded-full overflow-hidden flex bg-slate-100">
                        <div
                          style={{ width: `${b.drivers.uplandRainPct}%` }}
                          className="bg-teal-600"
                          title={`Upland Rain: ${b.drivers.uplandRainPct}%`}
                        />
                        <div
                          style={{ width: `${b.drivers.riverRisePct}%` }}
                          className="bg-sky-500"
                          title={`Calumpang Rise: ${b.drivers.riverRisePct}%`}
                        />
                        <div
                          style={{ width: `${b.drivers.pressureDeltaPct}%` }}
                          className="bg-amber-500"
                          title={`BMP280 ΔP: ${b.drivers.pressureDeltaPct}%`}
                        />
                        <div
                          style={{ width: `${b.drivers.coastalTideWindPct}%` }}
                          className="bg-rose-500"
                          title={`Bay Wind/Surge: ${b.drivers.coastalTideWindPct}%`}
                        />
                      </div>
                      <div className="mt-1 text-[10px] text-slate-500">
                        Top: <span className="text-slate-700 font-medium">{b.primaryDriver}</span>
                      </div>
                    </td>
                    <td className="py-3 px-3 max-w-xs text-[11px] text-slate-600 leading-snug">
                      {b.recommendedAction}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button
                        type="button"
                        onClick={() => onInspectBarangayIn3D(b.zone.id)}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-[11px] font-medium transition-colors cursor-pointer"
                      >
                        <span>3D</span>
                        <ArrowUpRight className="w-3 h-3" />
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
  <div className="p-2.5 rounded-xl bg-slate-50/80 border border-slate-200/70 flex items-start gap-2.5">
    <div className="mt-0.5 p-1.5 rounded-lg bg-white border border-slate-200 shrink-0">
      {icon}
    </div>
    <div>
      <div className="font-semibold text-slate-900">{title}</div>
      <div className="text-[11px] text-slate-600 mt-0.5 leading-snug">{desc}</div>
    </div>
  </div>
);
