import React, { useEffect, useRef } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import {
  ArrowLeft,
  ArrowUpRight,
  ChevronRight,
  Droplets,
  Gauge,
  MapPin,
  Wind,
  Zap,
  Camera,
  Eye,
} from "lucide-react";
import {
  PreparedNodeModel,
  animateNodeModel,
  instantiateNodeModel,
} from "../engine/modelLoader";
import {
  BarangayAttention,
  NodeTelemetry,
  RiskLevel,
  SimulationState,
} from "../engine/simulation";

interface NodeInspectorDrawerProps {
  sim: SimulationState;
  selectedNode: NodeTelemetry | null;
  onClearSelection: () => void;
  onSelectBarangay: (barangayId: string) => void;
  onSelectNode: (nodeId: string) => void;
  onOpenFull3DStudio: (kind: "bundok" | "kapatagan") => void;
}

function riskBadgeStyle(level: RiskLevel): string {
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

function riskLabel(level: RiskLevel): string {
  switch (level) {
    case "critical":
      return "Critical";
    case "elevated":
      return "Elevated";
    case "watch":
      return "Watch";
    default:
      return "Nominal";
  }
}

const MiniNode3DPreview: React.FC<{ node: NodeTelemetry }> = ({ node }) => {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const telemetryRef = useRef(node);
  telemetryRef.current = node;

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#F1F5F9");

    const width = container.clientWidth || 320;
    const height = container.clientHeight || 184;
    const camera = new THREE.PerspectiveCamera(34, width / height, 0.02, 10);
    camera.position.set(0.32, 0.28, 0.42);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(width, height);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.08;
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.enablePan = false;
    controls.minDistance = 0.25;
    controls.maxDistance = 0.95;
    controls.target.set(0, 0.14, 0);

    const hemi = new THREE.HemisphereLight(0xffffff, 0xcbd5e1, 1.35);
    scene.add(hemi);
    const key = new THREE.DirectionalLight(0xffffff, 1.5);
    key.position.set(1.2, 2.0, 1.4);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0xe0f2fe, 0.7);
    rim.position.set(-1.1, 0.8, -1.2);
    scene.add(rim);

    const disc = new THREE.Mesh(
      new THREE.CylinderGeometry(0.18, 0.19, 0.008, 48),
      new THREE.MeshStandardMaterial({ color: "#E2E8F0", roughness: 0.7 }),
    );
    disc.position.y = -0.004;
    scene.add(disc);

    let disposed = false;
    let activeModel: PreparedNodeModel | null = null;

    instantiateNodeModel(node.spec.kind).then((m) => {
      if (disposed) return;
      activeModel = m;
      scene.add(m.root);
    });

    const clock = new THREE.Clock();
    let rafId = 0;
    const renderLoop = () => {
      if (disposed) return;
      const t = clock.getElapsedTime();
      const cur = telemetryRef.current;
      if (activeModel) {
        animateNodeModel(activeModel, t, 0, {
          windSpeedMs: cur.windSpeedMs,
          windDirDeg: cur.windDirDeg,
          rainRateMmH: cur.rainRateMmH,
          riverLevelM: cur.riverLevelM,
        });
      }
      controls.update();
      renderer.render(scene, camera);
      rafId = requestAnimationFrame(renderLoop);
    };
    renderLoop();

    const ro = new ResizeObserver(() => {
      if (!container) return;
      const w = container.clientWidth || 320;
      const h = container.clientHeight || 184;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    });
    ro.observe(container);

    return () => {
      disposed = true;
      cancelAnimationFrame(rafId);
      ro.disconnect();
      controls.dispose();
      renderer.dispose();
    };
  }, [node.spec.kind]);

  return (
    <div className="relative rounded-xl overflow-hidden border border-slate-200 bg-slate-100">
      <div ref={mountRef} className="w-full h-[184px]" />
      <span className="absolute bottom-2 left-2 px-2 py-0.5 rounded-md bg-white/85 backdrop-blur-xs border border-slate-200 text-[10px] font-medium text-slate-600">
        Drag to orbit · Live v3.0 Twin
      </span>
    </div>
  );
};

export const NodeInspectorDrawer: React.FC<NodeInspectorDrawerProps> = ({
  sim,
  selectedNode,
  onClearSelection,
  onSelectBarangay,
  onSelectNode,
  onOpenFull3DStudio,
}) => {
  if (!selectedNode) {
    const topBarangays: BarangayAttention[] = sim.barangays.slice(0, 7);
    return (
      <aside className="w-full lg:w-[368px] bg-white/95 backdrop-blur-md border-t lg:border-t-0 lg:border-l border-slate-200 flex flex-col shrink-0 overflow-hidden">
        <div className="px-4 py-3.5 border-b border-slate-100 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">
              Priority Attention Areas
            </h2>
            <p className="text-[11px] text-slate-500 mt-0.5">
              ST-GNN ranked barangays · Click to inspect on map
            </p>
          </div>
          <span className="px-2 py-0.5 rounded-full text-[11px] font-medium bg-slate-100 text-slate-700 font-mono-num">
            {sim.attentionCount} Flagged
          </span>
        </div>

        <div className="flex-1 overflow-y-auto p-3 space-y-2">
          {topBarangays.map((b, rank) => {
            const matchingNode = sim.activeNodes.find(
              (n) => n.spec.barangayId === b.zone.id,
            );
            return (
              <div
                key={b.zone.id}
                onClick={() => onSelectBarangay(b.zone.id)}
                className="group p-3 rounded-xl border border-slate-200/90 bg-white hover:border-teal-600/40 hover:shadow-xs transition-all cursor-pointer"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <span className="text-[10px] font-mono-num text-slate-400">
                        #{rank + 1}
                      </span>
                      <h3 className="text-xs font-semibold text-slate-900 truncate">
                        {b.zone.name}
                      </h3>
                    </div>
                    <p className="text-[11px] text-slate-500 mt-0.5">
                      Driver: <span className="text-slate-700 font-medium">{b.primaryDriver}</span>
                    </p>
                  </div>

                  <span
                    className={`px-2 py-0.5 rounded-md text-[11px] font-semibold border font-mono-num shrink-0 ${riskBadgeStyle(
                      b.riskLevel,
                    )}`}
                  >
                    {b.riskScore} · {riskLabel(b.riskLevel)}
                  </span>
                </div>

                {/* Clean 1-row metrics */}
                <div className="mt-2.5 flex items-center justify-between text-[11px] text-slate-600 font-mono-num">
                  <span>Peak {b.predictedPeakDepthM.toFixed(2)}m</span>
                  <span>Lead ~{b.timeToPeakMin}m</span>
                  <span>Conf {b.confidencePct}%</span>
                  {matchingNode ? (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onSelectNode(matchingNode.spec.id);
                      }}
                      className="text-teal-700 hover:text-teal-900 font-sans font-medium flex items-center gap-0.5 cursor-pointer"
                    >
                      <span>{matchingNode.spec.code}</span>
                      <ChevronRight className="w-3 h-3" />
                    </button>
                  ) : (
                    <span className="text-amber-700 font-sans text-[10px]">Blind spot</span>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        <div className="px-4 py-3 border-t border-slate-100 bg-slate-50/70 text-[11px] text-slate-500 flex items-center justify-between">
          <span>Coverage: <strong className="text-slate-800 font-mono-num">{sim.gridScaleSummary.coveragePct}%</strong></span>
          <span>RMSE: <strong className="text-slate-800 font-mono-num">±{sim.gridScaleSummary.floodRmseM.toFixed(2)}m</strong></span>
          <span>Click any 3D unit</span>
        </div>
      </aside>
    );
  }

  const isBundok = selectedNode.spec.kind === "bundok";

  return (
    <aside className="w-full lg:w-[368px] bg-white/95 backdrop-blur-md border-t lg:border-t-0 lg:border-l border-slate-200 flex flex-col shrink-0 overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={onClearSelection}
          className="flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-slate-900 cursor-pointer"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Priority Areas</span>
        </button>

        <span
          className={`px-2 py-0.5 rounded-md text-[11px] font-semibold border font-mono-num ${riskBadgeStyle(
            selectedNode.status,
          )}`}
        >
          {selectedNode.spec.code} · {riskLabel(selectedNode.status)}
        </span>
      </div>

      {/* Body */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3.5">
        <div>
          <div className="flex items-center gap-1.5">
            <span
              className={`px-2 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wide ${
                isBundok
                  ? "bg-blue-50 text-blue-700 border border-blue-200"
                  : "bg-teal-50 text-teal-800 border border-teal-200"
              }`}
            >
              {isBundok ? "Bundok Weather Unit" : "Kapatagan Flood Hub"}
            </span>
            <span className="text-[11px] text-slate-500 font-mono-num">
              {selectedNode.spec.elevationM}m ASL
            </span>
          </div>
          <h3 className="text-base font-semibold text-slate-900 mt-1.5">
            {selectedNode.spec.name}
          </h3>
          <p className="text-xs text-slate-500 flex items-center gap-1 mt-0.5">
            <MapPin className="w-3.5 h-3.5 text-slate-400" />
            <span>{selectedNode.spec.barangayName}</span>
          </p>
        </div>

        {/* Live Interactive 3D Hardware Twin */}
        <MiniNode3DPreview node={selectedNode} />

        {/* Telemetry Readout Grid */}
        <div className="grid grid-cols-2 gap-2.5">
          {isBundok ? (
            <>
              <MetricTile
                icon={<Wind className="w-3.5 h-3.5 text-blue-600" />}
                label="Wind / Gray Sector"
                value={`${selectedNode.windSpeedMs} m/s`}
                sub={`${selectedNode.compassLabel} (${selectedNode.windDirDeg}°) · G${selectedNode.windGustMs}`}
              />
              <MetricTile
                icon={<Gauge className="w-3.5 h-3.5 text-slate-600" />}
                label="Bosch BMP280"
                value={`${selectedNode.pressureHpa} hPa`}
                sub={`3h trend ${selectedNode.pressureTrend3h} hPa`}
              />
              <MetricTile
                icon={<Droplets className="w-3.5 h-3.5 text-teal-600" />}
                label="Baybay Climate"
                value={`${selectedNode.humidityPct}% RH`}
                sub={`${selectedNode.tempC}°C · MQ135 idx ${selectedNode.airIndex}`}
              />
              <MetricTile
                icon={<Zap className="w-3.5 h-3.5 text-amber-600" />}
                label="Kuryente AC Rig"
                value={selectedNode.outageFlag ? "OUTAGE" : `${selectedNode.gridVoltageV} V`}
                sub={selectedNode.outageFlag ? "0 Hz line loss" : `${selectedNode.gridFreqHz.toFixed(1)} Hz · Lux ${(selectedNode.lux / 1000).toFixed(1)}k`}
              />
            </>
          ) : (
            <>
              <MetricTile
                icon={<Droplets className="w-3.5 h-3.5 text-teal-600" />}
                label="Tipping Rain (IR)"
                value={`${selectedNode.rainRateMmH} mm/h`}
                sub={`${selectedNode.rainAccumMm} mm · Prox ${selectedNode.proxState}`}
              />
              <MetricTile
                icon={<Eye className="w-3.5 h-3.5 text-sky-600" />}
                label="Ilog Ultrasonic"
                value={`${selectedNode.riverLevelM} m`}
                sub={`+${selectedNode.riseRateCmMin} cm/min · 82.17cm²`}
              />
              <MetricTile
                icon={<Gauge className="w-3.5 h-3.5 text-slate-600" />}
                label="BMP280 & ΔP"
                value={`${selectedNode.pressureHpa} hPa`}
                sub={`Cross-node ΔP ${selectedNode.deltaPHpa} hPa`}
              />
              <MetricTile
                icon={<Camera className="w-3.5 h-3.5 text-rose-600" />}
                label="Eye OV2640 Cam"
                value={selectedNode.eyeAlertActive ? "Triggered" : "Standby"}
                sub={`Water mask ${selectedNode.eyeWaterRatioPct}% frame`}
              />
            </>
          )}
        </div>

        {/* Radio & Power Strip */}
        <div className="px-3 py-2 rounded-xl bg-slate-50 border border-slate-200/80 flex items-center justify-between text-[11px] text-slate-600 font-mono-num">
          <span>18650: {selectedNode.batteryPct}%</span>
          <span>ESP-NOW: {selectedNode.rssiDbm} dBm</span>
          <span>158×90×60 IP65</span>
        </div>

        <button
          type="button"
          onClick={() => onOpenFull3DStudio(selectedNode.spec.kind)}
          className="w-full py-2 px-3 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-medium flex items-center justify-center gap-1.5 transition-colors cursor-pointer"
        >
          <span>Open Full 3D Node Twin</span>
          <ArrowUpRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </aside>
  );
};

const MetricTile: React.FC<{
  icon: React.ReactNode;
  label: string;
  value: string;
  sub: string;
}> = ({ icon, label, value, sub }) => (
  <div className="p-2.5 rounded-xl bg-slate-50/80 border border-slate-200/80">
    <div className="flex items-center gap-1.5 text-[11px] text-slate-500">
      {icon}
      <span className="truncate">{label}</span>
    </div>
    <div className="mt-1 text-sm font-semibold text-slate-900 font-mono-num">
      {value}
    </div>
    <div className="mt-0.5 text-[10px] text-slate-500 font-mono-num truncate">
      {sub}
    </div>
  </div>
);
