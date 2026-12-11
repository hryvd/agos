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
      return "#FF4014";
    case "elevated":
      return "#ff8a4c";
    case "watch":
      return "#d4d4d8";
    default:
      return "#629e68";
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
  const bayPolygonPath = useMemo(() => {
    const start = sceneToSvgPercent(SHORELINE_SCENE[0].x, SHORELINE_SCENE[0].z);
    const polyPts = [
      ...SHORELINE_SCENE.map((p) => sceneToSvgPercent(p.x, p.z)),
      { px: 100, py: 100 },
      { px: 0, py: 100 },
      { px: 0, py: start.py },
    ];
    return (
      polyPts
        .map((p, i) => `${i === 0 ? "M" : "L"}${p.px.toFixed(2)},${p.py.toFixed(2)}`)
        .join(" ") + " Z"
    );
  }, []);

  const riverPath = useMemo(() => pointsToSvgPath(CALUMPANG_MAIN_SCENE), []);
  const northTribPath = useMemo(() => pointsToSvgPath(NORTH_TRIB_SCENE), []);
  const eastTribPath = useMemo(() => pointsToSvgPath(EAST_TRIB_SCENE), []);

  const nodeMap = useMemo(
    () => new Map(sim.activeNodes.map((n) => [n.spec.id, n])),
    [sim.activeNodes],
  );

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
    <div className="w-full h-full bg-black flex items-center justify-center p-4 overflow-hidden">
      <div className="relative w-full h-full max-w-[1040px] max-h-[820px] bg-black frame-cross rounded-2xl overflow-hidden">
        <svg
          viewBox="0 0 100 100"
          preserveAspectRatio="xMidYMid meet"
          className="w-full h-full select-none"
        >
          <defs>
            <radialGradient id="uplandSlope" cx="84%" cy="38%" r="48%">
              <stop offset="0%" stopColor="#141820" stopOpacity="0.95" />
              <stop offset="55%" stopColor="#0c0e13" stopOpacity="0.65" />
              <stop offset="100%" stopColor="#090a0d" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="bayWater" x1="0" y1="1" x2="1" y2="0">
              <stop offset="0%" stopColor="#030508" />
              <stop offset="100%" stopColor="#060a10" />
            </linearGradient>
            <filter id="heatBlur" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur
                stdDeviation={sim.gridScale === 2 ? "4.0" : sim.gridScale === 12 ? "2.8" : "2.1"}
              />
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
              <path d="M0,0 L6,3 L0,6 z" fill="#d4d4d8" fillOpacity="0.55" />
            </marker>
          </defs>

          {/* Obsidian Landmass Base */}
          <rect x="0" y="0" width="100" height="100" fill="#090a0d" />
          <rect x="0" y="0" width="100" height="100" fill="url(#uplandSlope)" />

          {/* Architectural Topo Grid */}
          {[20, 40, 60, 80].map((v) => (
            <g key={v} stroke="rgba(244,244,246,0.06)" strokeWidth="0.14">
              <line x1={v} y1="0" x2={v} y2="100" />
              <line x1="0" y1={v} x2="100" y2={v} />
            </g>
          ))}

          {/* Batangas Bay Void */}
          <path
            d={bayPolygonPath}
            fill="url(#bayWater)"
            stroke="rgba(244,244,246,0.14)"
            strokeWidth="0.32"
          />

          {/* Calumpang River & Tributaries */}
          <path
            d={northTribPath}
            fill="none"
            stroke="#8a8a93"
            strokeWidth="0.42"
            strokeLinecap="round"
            opacity="0.45"
          />
          <path
            d={eastTribPath}
            fill="none"
            stroke="#8a8a93"
            strokeWidth="0.42"
            strokeLinecap="round"
            opacity="0.45"
          />
          <path
            d={riverPath}
            fill="none"
            stroke="#e4e4e7"
            strokeWidth={0.9 + sim.riverStageOffsetM * 0.25}
            strokeLinecap="round"
            strokeLinejoin="round"
            opacity="0.72"
          />

          {/* AI ST-GNN Vermilion Attention Heatmap */}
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

          {/* ESP-NOW / LoRa Sage Mesh Arcs */}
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
                  stroke="#629e68"
                  strokeWidth="0.22"
                  strokeDasharray="0.9 0.7"
                  strokeOpacity="0.48"
                />
              );
            })}

          {/* Silver Wind Flow Vectors */}
          {showWindFlow &&
            windVectors.map((w, idx) => (
              <line
                key={`wv-${idx}`}
                x1={w.px}
                y1={w.py}
                x2={w.px + w.dx}
                y2={w.py + w.dy}
                stroke="#d4d4d8"
                strokeWidth="0.24"
                strokeOpacity="0.45"
                markerEnd="url(#windArrow)"
              />
            ))}

          {/* Landmark Labels */}
          <text
            x="14"
            y="84"
            fill="#5c5c64"
            fontSize="2.4"
            fontWeight="600"
            letterSpacing="0.4"
            opacity="0.85"
          >
            BATANGAS BAY
          </text>
          <text
            x="48"
            y="58"
            fill="#8a8a93"
            fontSize="1.65"
            fontWeight="500"
            transform="rotate(-38 48 58)"
            opacity="0.8"
          >
            Calumpang River
          </text>

          {/* Barangay Labels */}
          {BARANGAYS.map((z) => {
            const { px, py } = sceneToSvgPercent(z.x, z.z);
            const att = sim.barangays.find((item) => item.zone.id === z.id);
            const isCritical = att?.riskLevel === "critical";
            const isElevated = att?.riskLevel === "elevated";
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
                  fontSize="1.6"
                  fontWeight={isCritical || isElevated ? "700" : "500"}
                  fill={isCritical ? "#FF4014" : isElevated ? "#ff8a4c" : "#8a8a93"}
                  opacity={isCritical || isElevated ? 0.96 : 0.72}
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
                    fill={isSelected ? "#f4f4f6" : badgeColor}
                    fillOpacity="0.22"
                  />
                )}
                {isBundok ? (
                  <polygon
                    points={`${px},${py - 1.15} ${px + 1.15},${py} ${px},${py + 1.15} ${px - 1.15},${py}`}
                    fill={isSelected ? "#ffffff" : "#f4f4f6"}
                    stroke="#000000"
                    strokeWidth="0.32"
                  />
                ) : (
                  <circle
                    cx={px}
                    cy={py}
                    r="1.05"
                    fill={isSelected ? "#ffffff" : "#629e68"}
                    stroke="#000000"
                    strokeWidth="0.32"
                  />
                )}
                <circle
                  cx={px + 0.85}
                  cy={py - 0.85}
                  r="0.44"
                  fill={badgeColor}
                  stroke="#000000"
                  strokeWidth="0.16"
                />
                {isSelected && (
                  <text
                    x={px}
                    y={py + 2.6}
                    textAnchor="middle"
                    fontSize="1.75"
                    fontWeight="700"
                    fill="#f4f4f6"
                  >
                    {n.spec.code}
                  </text>
                )}
              </g>
            );
          })}
        </svg>

        {/* Minimal Optical-Glass Legend */}
        <div className="liquid-lens--subtle frame-cross absolute bottom-3 right-3 rounded-xl px-3 py-2 text-[10px] font-mono-num uppercase tracking-wider text-[#8a8a93] flex items-center gap-3">
          <span className="flex items-center gap-1.5 text-[#f4f4f6]">
            <span className="w-2 h-2 rotate-45 bg-[#f4f4f6] inline-block" />
            Bundok ({sim.totalBundokCount})
          </span>
          <span className="flex items-center gap-1.5 text-[#629e68]">
            <span className="w-2 h-2 rounded-full bg-[#629e68] inline-block" />
            Kapatagan ({sim.totalKapataganCount})
          </span>
          <span className="text-[#5c5c64]">//</span>
          <span className="text-[#8a8a93]">1:90m Civic Projection</span>
        </div>
      </div>
    </div>
  );
};
