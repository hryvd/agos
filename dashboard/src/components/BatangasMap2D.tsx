import React, { useMemo } from "react";
import {
  BARANGAYS,
  CALUMPANG_MAIN_SCENE,
  EAST_TRIB_SCENE,
  NORTH_TRIB_SCENE,
  SHORELINE_SCENE,
  sceneToSvgPercent,
} from "../data/batangasCity";
import { RiskLevel, SimulationState } from "../engine/simulation";

interface BatangasMap2DProps {
  sim: SimulationState;
  selectedNodeId: string | null;
  onSelectNode: (nodeId: string) => void;
  onFocusBarangay: (barangayId: string) => void;
  showHeatmap: boolean;
  showMeshLinks: boolean;
  showWindFlow: boolean;
}

function pointsToSvgPath(pts: Array<{ x: number; z: number }>, close = false): string {
  if (pts.length === 0) return "";
  const segs = pts.map((p, i) => {
    const { px, py } = sceneToSvgPercent(p.x, p.z);
    return `${i === 0 ? "M" : "L"}${px.toFixed(2)},${py.toFixed(2)}`;
  });
  return close ? `${segs.join(" ")} Z` : segs.join(" ");
}

function riskFill(level: RiskLevel): string {
  switch (level) {
    case "critical":
      return "#E11D48";
    case "elevated":
      return "#D97706";
    case "watch":
      return "#0284C7";
    default:
      return "#0F766E";
  }
}

export const BatangasMap2D: React.FC<BatangasMap2DProps> = ({
  sim,
  selectedNodeId,
  onSelectNode,
  onFocusBarangay,
  showHeatmap,
  showMeshLinks,
  showWindFlow,
}) => {
  // Batangas Bay filled polygon on the SW corner bounded by shoreline + SW map corners
  const bayPolygonPath = useMemo(() => {
    const start = sceneToSvgPercent(SHORELINE_SCENE[0].x, SHORELINE_SCENE[0].z);
    const polyPts = [
      ...SHORELINE_SCENE.map((p) => sceneToSvgPercent(p.x, p.z)),
      { px: 100, py: 100 },
      { px: 0, py: 100 },
      { px: 0, py: start.py },
    ];
    return polyPts
      .map((p, i) => `${i === 0 ? "M" : "L"}${p.px.toFixed(2)},${p.py.toFixed(2)}`)
      .join(" ") + " Z";
  }, []);

  const riverPath = useMemo(() => pointsToSvgPath(CALUMPANG_MAIN_SCENE), []);
  const northTribPath = useMemo(() => pointsToSvgPath(NORTH_TRIB_SCENE), []);
  const eastTribPath = useMemo(() => pointsToSvgPath(EAST_TRIB_SCENE), []);

  const nodeMap = useMemo(
    () => new Map(sim.activeNodes.map((n) => [n.spec.id, n])),
    [sim.activeNodes],
  );

  // Clean grid of wind vectors across Batangas City
  const windVectors = useMemo(() => {
    const items: Array<{ px: number; py: number; dx: number; dy: number }> = [];
    for (let gx = -52; gx <= 52; gx += 18) {
      for (let gz = -48; gz <= 48; gz += 18) {
        const w = sim.sampleWindVector(gx, gz);
        const { px, py } = sceneToSvgPercent(gx, gz);
        const norm = Math.max(1e-4, Math.hypot(w.vx, w.vz));
        const len = 2.6 + Math.min(2.2, w.speedMs * 0.08);
        items.push({
          px,
          py,
          dx: (w.vx / norm) * len,
          dy: (w.vz / norm) * len,
        });
      }
    }
    return items;
  }, [sim]);

  return (
    <div className="w-full h-full bg-[#EEF2F6] flex items-center justify-center p-4 overflow-hidden">
      <div className="relative w-full h-full max-w-[1040px] max-h-[820px] bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <svg
          viewBox="0 0 100 100"
          preserveAspectRatio="xMidYMid meet"
          className="w-full h-full select-none"
        >
          <defs>
            <radialGradient id="uplandSlope" cx="84%" cy="38%" r="48%">
              <stop offset="0%" stopColor="#DCE5D7" stopOpacity="0.92" />
              <stop offset="55%" stopColor="#EBF0E8" stopOpacity="0.55" />
              <stop offset="100%" stopColor="#F8FAFC" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="bayWater" x1="0" y1="1" x2="1" y2="0">
              <stop offset="0%" stopColor="#B8DCE8" />
              <stop offset="100%" stopColor="#CFE8F1" />
            </linearGradient>
            <filter id="heatBlur" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur stdDeviation={sim.gridScale === 2 ? "4.0" : sim.gridScale === 12 ? "2.8" : "2.1"} />
            </filter>
            <marker
              id="windArrow"
              viewBox="0 0 6 6"
              refX="5"
              refY="3"
              markerWidth="3.2"
              markerHeight="3.2"
              orient="auto"
            >
              <path d="M0,0 L6,3 L0,6 z" fill="#475569" fillOpacity="0.55" />
            </marker>
          </defs>

          {/* Land mass base */}
          <rect x="0" y="0" width="100" height="100" fill="#F8FAFC" />
          <rect x="0" y="0" width="100" height="100" fill="url(#uplandSlope)" />

          {/* Clean architectural topo grid lines */}
          {[20, 40, 60, 80].map((v) => (
            <g key={v} stroke="#E2E8F0" strokeWidth="0.14">
              <line x1={v} y1="0" x2={v} y2="100" />
              <line x1="0" y1={v} x2="100" y2={v} />
            </g>
          ))}

          {/* Batangas Bay */}
          <path d={bayPolygonPath} fill="url(#bayWater)" stroke="#93C5D8" strokeWidth="0.35" />

          {/* Tributaries & Calumpang River */}
          <path
            d={northTribPath}
            fill="none"
            stroke="#60A5FA"
            strokeWidth="0.45"
            strokeLinecap="round"
            opacity="0.7"
          />
          <path
            d={eastTribPath}
            fill="none"
            stroke="#60A5FA"
            strokeWidth="0.45"
            strokeLinecap="round"
            opacity="0.7"
          />
          <path
            d={riverPath}
            fill="none"
            stroke="#38BDF8"
            strokeWidth={0.95 + sim.riverStageOffsetM * 0.25}
            strokeLinecap="round"
            strokeLinejoin="round"
            opacity="0.88"
          />

          {/* AI Deep Learning Attention Heatmap */}
          {showHeatmap && (
            <g filter="url(#heatBlur)">
              {sim.barangays.map((b) => {
                if (b.riskScore < 28) return null;
                const { px, py } = sceneToSvgPercent(b.zone.x, b.zone.z);
                const r =
                  (b.zone.radiusUnits / 140) *
                  100 *
                  (sim.gridScale === 2 ? 1.35 : 0.92);
                return (
                  <circle
                    key={`heat-${b.zone.id}`}
                    cx={px}
                    cy={py}
                    r={r}
                    fill={riskFill(b.riskLevel)}
                    fillOpacity={Math.min(0.42, (b.riskScore / 100) * 0.45)}
                  />
                );
              })}
            </g>
          )}

          {/* ESP-NOW / LoRa Mesh Telemetry Arcs */}
          {showMeshLinks &&
            sim.activeNodes.map((n) => {
              if (!n.spec.uplinkTargetId) return null;
              const target = nodeMap.get(n.spec.uplinkTargetId) ?? nodeMap.get("BG-KAP-01");
              if (!target) return null;
              const a = sceneToSvgPercent(n.spec.x, n.spec.z);
              const b = sceneToSvgPercent(target.spec.x, target.spec.z);
              const mx = (a.px + b.px) / 2;
              const my = (a.py + b.py) / 2 - 2.4;
              return (
                <path
                  key={`link-${n.spec.id}`}
                  d={`M${a.px.toFixed(2)},${a.py.toFixed(2)} Q${mx.toFixed(2)},${my.toFixed(2)} ${b.px.toFixed(2)},${b.py.toFixed(2)}`}
                  fill="none"
                  stroke="#0F766E"
                  strokeWidth="0.22"
                  strokeDasharray="0.9 0.7"
                  strokeOpacity="0.45"
                />
              );
            })}

          {/* Subtle Wind Flow Vectors */}
          {showWindFlow &&
            windVectors.map((w, idx) => (
              <line
                key={`wv-${idx}`}
                x1={w.px}
                y1={w.py}
                x2={w.px + w.dx}
                y2={w.py + w.dy}
                stroke="#475569"
                strokeWidth="0.25"
                strokeOpacity="0.55"
                markerEnd="url(#windArrow)"
              />
            ))}

          {/* Water body & Landmark Annotations */}
          <text
            x="14"
            y="84"
            fill="#0369A1"
            fontSize="2.5"
            fontWeight="600"
            letterSpacing="0.35"
            opacity="0.7"
          >
            BATANGAS BAY
          </text>
          <text
            x="48"
            y="58"
            fill="#0284C7"
            fontSize="1.7"
            fontWeight="600"
            transform="rotate(-38 48 58)"
            opacity="0.85"
          >
            Calumpang River
          </text>

          {/* Barangay Reference Labels */}
          {BARANGAYS.map((z) => {
            const { px, py } = sceneToSvgPercent(z.x, z.z);
            const att = sim.barangays.find((item) => item.zone.id === z.id);
            const isHot = att && (att.riskLevel === "critical" || att.riskLevel === "elevated");
            return (
              <g
                key={z.id}
                onClick={() => onFocusBarangay(z.id)}
                className="cursor-pointer"
              >
                <text
                  x={px}
                  y={py - 1.5}
                  textAnchor="middle"
                  fontSize="1.65"
                  fontWeight={isHot ? "700" : "500"}
                  fill={isHot ? "#9F1239" : "#475569"}
                  opacity={isHot ? 0.95 : 0.72}
                >
                  {z.name.replace("Brgy. ", "")}
                </text>
              </g>
            );
          })}

          {/* Active Hardware Nodes */}
          {sim.activeNodes.map((n) => {
            const { px, py } = sceneToSvgPercent(n.spec.x, n.spec.z);
            const isSelected = n.spec.id === selectedNodeId;
            const isBundok = n.spec.kind === "bundok";
            const badgeColor = riskFill(n.status);
            return (
              <g
                key={n.spec.id}
                onClick={() => onSelectNode(n.spec.id)}
                className="cursor-pointer"
              >
                {(isSelected || n.status === "critical") && (
                  <circle
                    cx={px}
                    cy={py}
                    r={isSelected ? 2.6 : 2.1}
                    fill={badgeColor}
                    fillOpacity="0.2"
                  />
                )}
                {isBundok ? (
                  <polygon
                    points={`${px},${py - 1.15} ${px + 1.15},${py} ${px},${py + 1.15} ${px - 1.15},${py}`}
                    fill={isSelected ? "#1D4ED8" : "#2563EB"}
                    stroke="#FFFFFF"
                    strokeWidth="0.32"
                  />
                ) : (
                  <circle
                    cx={px}
                    cy={py}
                    r="1.05"
                    fill={isSelected ? "#0F766E" : "#0D9488"}
                    stroke="#FFFFFF"
                    strokeWidth="0.32"
                  />
                )}
                <circle cx={px + 0.85} cy={py - 0.85} r="0.42" fill={badgeColor} stroke="#fff" strokeWidth="0.15" />
                {isSelected && (
                  <text
                    x={px}
                    y={py + 2.6}
                    textAnchor="middle"
                    fontSize="1.8"
                    fontWeight="700"
                    fill="#0F172A"
                  >
                    {n.spec.code}
                  </text>
                )}
              </g>
            );
          })}
        </svg>

        {/* Minimal Map Legend */}
        <div className="absolute bottom-3 right-3 bg-white/90 backdrop-blur-sm border border-slate-200 rounded-xl px-3 py-2 text-[11px] text-slate-600 flex items-center gap-3 shadow-xs">
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rotate-45 bg-blue-600 inline-block rounded-[1px]" />
            Bundok ({sim.totalBundokCount})
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-teal-600 inline-block" />
            Kapatagan ({sim.totalKapataganCount})
          </span>
          <span className="text-slate-300">|</span>
          <span className="font-mono-num text-slate-500">1:90m Civic Projection</span>
        </div>
      </div>
    </div>
  );
};
