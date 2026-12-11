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
      return "bg-[#FF4014]/15 text-[#FF4014]";
    case "elevated":
      return "bg-[#ff8a4c]/15 text-[#ff8a4c]";
    case "watch":
      return "bg-white/[0.08] text-[#d4d4d8]";
    default:
      return "bg-[#629e68]/15 text-[#629e68]";
  }
}

function riskLabel(level: RiskLevel): string {
  switch (level) {
    case "critical":
      return "CRITICAL";
    case "elevated":
      return "ELEVATED";
    case "watch":
      return "WATCH";
    default:
      return "NOMINAL";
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
    scene.background = new THREE.Color("#000000");

    const width = container.clientWidth || 320;
    const height = container.clientHeight || 184;
    const camera = new THREE.PerspectiveCamera(34, width / height, 0.02, 10);
    camera.position.set(0.32, 0.28, 0.42);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(width, height);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.12;
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.enablePan = false;
    controls.minDistance = 0.25;
    controls.maxDistance = 0.95;
    controls.target.set(0, 0.14, 0);

    const hemi = new THREE.HemisphereLight(0xd4d4d8, 0x050507, 1.05);
    scene.add(hemi);
    const key = new THREE.DirectionalLight(0xf8fafc, 1.75);
    key.position.set(1.2, 2.0, 1.4);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0xe2e8f0, 0.75);
    rim.position.set(-1.1, 0.8, -1.2);
    scene.add(rim);
    const accent = new THREE.DirectionalLight(0xff4014, 0.35);
    accent.position.set(0.9, 0.6, -1.3);
    scene.add(accent);

    const discGeo = new THREE.CylinderGeometry(0.18, 0.19, 0.008, 48);
    const discMat = new THREE.MeshStandardMaterial({
      color: "#09090d",
      roughness: 0.38,
      metalness: 0.4,
    });
    const disc = new THREE.Mesh(discGeo, discMat);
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
      discGeo.dispose();
      discMat.dispose();
      controls.dispose();
      renderer.dispose();
    };
  }, [node.spec.kind]);

  return (
    <div className="relative frame-cross rounded-xl overflow-hidden bg-black">
      <div ref={mountRef} className="w-full h-[184px]" />
      <span className="liquid-lens--subtle absolute bottom-2 left-2 px-2 py-0.5 rounded-md font-mono-num text-[9px] uppercase tracking-wider text-[#8a8a93]">
        DRAG TO ORBIT // LIVE v3.0 TWIN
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
      <aside className="w-full lg:w-[368px] bg-[#050507]/95 backdrop-blur-md border-t lg:border-t-0 lg:border-l border-white/[0.06] flex flex-col shrink-0 overflow-hidden">
        <div className="px-4 py-3.5 border-b border-white/[0.06] flex items-center justify-between">
          <div>
            <h2 className="font-display text-sm font-semibold text-[#f4f4f6] tracking-tight">
              Priority Attention Areas
            </h2>
            <p className="font-mono-num text-[10px] uppercase tracking-wider text-[#8a8a93] mt-0.5">
              ST-GNN RANKED BARANGAYS // INSPECT
            </p>
          </div>
          <span className="px-2.5 py-0.5 rounded-full text-[10px] font-mono-num uppercase tracking-wider bg-white/[0.06] text-[#f4f4f6]">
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
                className="liquid-lens--subtle liquid-lens--interactive p-3 rounded-xl"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <span className="text-[10px] font-mono-num text-[#5c5c64]">
                        #{rank + 1}
                      </span>
                      <h3 className="font-display text-xs font-semibold text-[#f4f4f6] truncate">
                        {b.zone.name}
                      </h3>
                    </div>
                    <p className="text-[11px] text-[#8a8a93] mt-0.5">
                      Driver: <span className="text-[#f4f4f6]">{b.primaryDriver}</span>
                    </p>
                  </div>

                  <span
                    className={`px-2 py-0.5 rounded-md text-[10px] font-semibold font-mono-num shrink-0 ${riskBadgeStyle(
                      b.riskLevel,
                    )}`}
                  >
                    {b.riskScore} · {riskLabel(b.riskLevel)}
                  </span>
                </div>

                <div className="mt-2.5 flex items-center justify-between text-[11px] text-[#8a8a93] font-mono-num">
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
                      className="text-[#f4f4f6] hover:text-[#FF4014] font-mono-num font-medium flex items-center gap-0.5 cursor-pointer transition-colors"
                    >
                      <span>{matchingNode.spec.code}</span>
                      <ChevronRight className="w-3 h-3" />
                    </button>
                  ) : (
                    <span className="text-[#FF4014] font-mono-num text-[10px] uppercase">
                      Blind spot
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        <div className="px-4 py-3 border-t border-white/[0.06] bg-black/80 text-[10px] font-mono-num uppercase tracking-wider text-[#8a8a93] flex items-center justify-between">
          <span>
            COV <strong className="text-[#f4f4f6]">{sim.gridScaleSummary.coveragePct}%</strong>
          </span>
          <span>
            RMSE <strong className="text-[#f4f4f6]">±{sim.gridScaleSummary.floodRmseM.toFixed(2)}m</strong>
          </span>
          <span className="text-[#5c5c64]">CLICK 3D UNIT</span>
        </div>
      </aside>
    );
  }

  const isBundok = selectedNode.spec.kind === "bundok";

  return (
    <aside className="w-full lg:w-[368px] bg-[#050507]/95 backdrop-blur-md border-t lg:border-t-0 lg:border-l border-white/[0.06] flex flex-col shrink-0 overflow-hidden">
      <div className="px-4 py-3 border-b border-white/[0.06] flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={onClearSelection}
          className="flex items-center gap-1.5 font-mono-num text-[11px] uppercase tracking-wider text-[#8a8a93] hover:text-[#f4f4f6] cursor-pointer transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5 text-[#FF4014]" />
          <span>Priority Areas</span>
        </button>

        <span
          className={`px-2 py-0.5 rounded-md text-[10px] font-semibold font-mono-num ${riskBadgeStyle(
            selectedNode.status,
          )}`}
        >
          {selectedNode.spec.code} · {riskLabel(selectedNode.status)}
        </span>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-3.5">
        <div>
          <div className="flex items-center gap-2">
            <span
              className={`px-2 py-0.5 rounded font-mono-num text-[10px] font-semibold uppercase tracking-wider ${
                isBundok
                  ? "bg-white/[0.08] text-[#f4f4f6]"
                  : "bg-[#629e68]/15 text-[#629e68]"
              }`}
            >
              {isBundok ? "Bundok Weather Unit" : "Kapatagan Flood Hub"}
            </span>
            <span className="text-[11px] text-[#8a8a93] font-mono-num">
              {selectedNode.spec.elevationM}m ASL
            </span>
          </div>
          <h3 className="font-display text-base font-semibold text-[#f4f4f6] mt-1.5">
            {selectedNode.spec.name}
          </h3>
          <p className="text-xs text-[#8a8a93] flex items-center gap-1 mt-0.5">
            <MapPin className="w-3.5 h-3.5 text-[#5c5c64]" />
            <span>{selectedNode.spec.barangayName}</span>
          </p>
        </div>

        <MiniNode3DPreview node={selectedNode} />

        <div className="grid grid-cols-2 gap-2.5">
          {isBundok ? (
            <>
              <MetricTile
                icon={<Wind className="w-3.5 h-3.5 text-[#f4f4f6]" />}
                label="Wind / Gray"
                value={`${selectedNode.windSpeedMs} m/s`}
                sub={`${selectedNode.compassLabel} (${selectedNode.windDirDeg}°) · G${selectedNode.windGustMs}`}
              />
              <MetricTile
                icon={<Gauge className="w-3.5 h-3.5 text-[#8a8a93]" />}
                label="Bosch BMP280"
                value={`${selectedNode.pressureHpa} hPa`}
                sub={`3h trend ${selectedNode.pressureTrend3h} hPa`}
              />
              <MetricTile
                icon={<Droplets className="w-3.5 h-3.5 text-[#629e68]" />}
                label="Baybay Climate"
                value={`${selectedNode.humidityPct}% RH`}
                sub={`${selectedNode.tempC}°C · MQ135 idx ${selectedNode.airIndex}`}
              />
              <MetricTile
                icon={<Zap className="w-3.5 h-3.5 text-[#FF4014]" />}
                label="Kuryente AC Rig"
                value={selectedNode.outageFlag ? "OUTAGE" : `${selectedNode.gridVoltageV} V`}
                sub={
                  selectedNode.outageFlag
                    ? "0 Hz line loss"
                    : `${selectedNode.gridFreqHz.toFixed(1)} Hz · Lux ${(selectedNode.lux / 1000).toFixed(1)}k`
                }
              />
            </>
          ) : (
            <>
              <MetricTile
                icon={<Droplets className="w-3.5 h-3.5 text-[#629e68]" />}
                label="Tipping Rain (IR)"
                value={`${selectedNode.rainRateMmH} mm/h`}
                sub={`${selectedNode.rainAccumMm} mm · Prox ${selectedNode.proxState}`}
              />
              <MetricTile
                icon={<Eye className="w-3.5 h-3.5 text-[#f4f4f6]" />}
                label="Ilog Ultrasonic"
                value={`${selectedNode.riverLevelM} m`}
                sub={`+${selectedNode.riseRateCmMin} cm/min · 82.17cm²`}
              />
              <MetricTile
                icon={<Gauge className="w-3.5 h-3.5 text-[#8a8a93]" />}
                label="BMP280 & ΔP"
                value={`${selectedNode.pressureHpa} hPa`}
                sub={`Cross-node ΔP ${selectedNode.deltaPHpa} hPa`}
              />
              <MetricTile
                icon={<Camera className="w-3.5 h-3.5 text-[#FF4014]" />}
                label="Eye OV2640 Cam"
                value={selectedNode.eyeAlertActive ? "Triggered" : "Standby"}
                sub={`Water mask ${selectedNode.eyeWaterRatioPct}% frame`}
              />
            </>
          )}
        </div>

        <div className="liquid-lens--subtle px-3 py-2 rounded-xl flex items-center justify-between text-[10px] text-[#8a8a93] font-mono-num">
          <span>18650: {selectedNode.batteryPct}%</span>
          <span>ESP-NOW: {selectedNode.rssiDbm} dBm</span>
          <span>158×90×60 IP65</span>
        </div>

        <button
          type="button"
          onClick={() => onOpenFull3DStudio(selectedNode.spec.kind)}
          className="liquid-lens liquid-lens--interactive frame-cross w-full py-2.5 px-3 rounded-xl text-[#f4f4f6] font-mono-num text-[11px] uppercase tracking-[0.14em] flex items-center justify-center gap-1.5"
        >
          <span>Open Full 3D Node Twin</span>
          <ArrowUpRight className="w-3.5 h-3.5 text-[#FF4014]" />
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
  <div className="liquid-lens--subtle p-2.5 rounded-xl">
    <div className="flex items-center gap-1.5 text-[10px] font-mono-num uppercase tracking-wider text-[#8a8a93]">
      {icon}
      <span className="truncate">{label}</span>
    </div>
    <div className="mt-1 font-display text-sm font-semibold text-[#f4f4f6]">
      {value}
    </div>
    <div className="mt-0.5 text-[10px] text-[#8a8a93] font-mono-num truncate">
      {sub}
    </div>
  </div>
);
