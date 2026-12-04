import React, { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { Box, Eye, Layers, RotateCcw, Sliders } from "lucide-react";
import { NodeKind } from "../data/batangasCity";
import {
  PreparedNodeModel,
  animateNodeModel,
  instantiateNodeModel,
} from "../engine/modelLoader";
import { SimulationState } from "../engine/simulation";

interface NodeTwinStudioProps {
  sim: SimulationState;
  kind: NodeKind;
  onChangeKind: (kind: NodeKind) => void;
}

interface HotspotItem {
  id: string;
  title: string;
  spec: string;
  anchorName: string;
  offset: [number, number, number];
  fallbackPos: THREE.Vector3;
}

const BUNDOK_HOTSPOTS: HotspotItem[] = [
  {
    id: "vane",
    title: "4× TCRT5000 Gray-Code Vane",
    spec: "16-sector optical disc (0.8mm 2-color swap) · Zero reed/magnet",
    anchorName: "Bundok_VanePivot",
    offset: [0, 0.045, 0],
    fallbackPos: new THREE.Vector3(-0.11, 0.21, 0.0),
  },
  {
    id: "anemo",
    title: "1× TCRT5000 Anemometer",
    spec: "8-stripe IR pulse tach · 608ZZ stainless bearings",
    anchorName: "Bundok_AnemoPivot",
    offset: [0, 0.045, 0],
    fallbackPos: new THREE.Vector3(0.09, 0.21, 0.0),
  },
  {
    id: "bmp",
    title: "Bosch BMP280 + Baybay Lounge",
    spec: "Louvered collar bay (I²C 0x76) + isolated DHT22/MQ135",
    anchorName: "B_Collar",
    offset: [0, 0.015, 0],
    fallbackPos: new THREE.Vector3(0.0, 0.095, -0.048),
  },
  {
    id: "box",
    title: "158×90×60 IP65 Box + 2mm TPU",
    spec: "4-layer 98×68 PCB · ESP32-S3 · Halo-free single status LED",
    anchorName: "B_JBox",
    offset: [0.04, 0.01, 0.03],
    fallbackPos: new THREE.Vector3(0.08, 0.04, 0.048),
  },
];

const KAPATAGAN_HOTSPOTS: HotspotItem[] = [
  {
    id: "funnel",
    title: "82.17 cm² Funnel & Debris Screen",
    spec: "Removable inset screen · 0.2 mm/tip (1.64 mL)",
    anchorName: "K_Funnel",
    offset: [0, 0.02, 0],
    fallbackPos: new THREE.Vector3(0.0, 0.23, 0.012),
  },
  {
    id: "bucket",
    title: "2× TCRT5000 Dry Rear Bucket",
    spec: "Matte white rocker ±6° · State (1,0) ↔ (0,1) · Window view",
    anchorName: "Kapatagan_BucketPivot",
    offset: [0, 0.02, 0],
    fallbackPos: new THREE.Vector3(0.0, 0.14, 0.04),
  },
  {
    id: "ilog",
    title: "Ilog Ultrasonic + BMP280 Cap",
    spec: "JSN-SR04T in Ø75mm clear tube + local c(T) baro compensation",
    anchorName: "K_IlogCap",
    offset: [0, 0.02, 0],
    fallbackPos: new THREE.Vector3(-0.136, 0.34, 0.0),
  },
  {
    id: "eye",
    title: "Eye OV2640 Camera Pod",
    spec: "Event-triggered SVGA snapshot + 470µF anti-brownout buffer",
    anchorName: "K_EyePod",
    offset: [0, 0.02, 0],
    fallbackPos: new THREE.Vector3(-0.136, 0.075, 0.15),
  },
];

export const NodeTwinStudio: React.FC<NodeTwinStudioProps> = ({
  sim,
  kind,
  onChangeKind,
}) => {
  const [exploded, setExploded] = useState(false);
  const [showHotspots, setShowHotspots] = useState(true);
  const [useBenchSliders, setUseBenchSliders] = useState(false);

  const [manualWindMs, setManualWindMs] = useState(14.5);
  const [manualWindDeg, setManualWindDeg] = useState(225);
  const [manualRainMmH, setManualRainMmH] = useState(58);
  const [manualRiverM, setManualRiverM] = useState(2.35);

  const containerRef = useRef<HTMLDivElement | null>(null);
  const labelLayerRef = useRef<HTMLDivElement | null>(null);

  const sampleNode =
    sim.activeNodes.find((n) => n.spec.kind === kind) ?? sim.activeNodes[0];

  const liveParamsRef = useRef({
    exploded,
    windSpeedMs: sampleNode?.windSpeedMs ?? 8,
    windDirDeg: sampleNode?.windDirDeg ?? 220,
    rainRateMmH: sampleNode?.rainRateMmH ?? 24,
    riverLevelM: sampleNode?.riverLevelM ?? 1.6,
  });

  liveParamsRef.current = {
    exploded,
    windSpeedMs: useBenchSliders ? manualWindMs : sampleNode?.windSpeedMs ?? 8,
    windDirDeg: useBenchSliders ? manualWindDeg : sampleNode?.windDirDeg ?? 220,
    rainRateMmH: useBenchSliders ? manualRainMmH : sampleNode?.rainRateMmH ?? 24,
    riverLevelM: useBenchSliders ? manualRiverM : sampleNode?.riverLevelM ?? 1.6,
  };

  const hotspots = kind === "bundok" ? BUNDOK_HOTSPOTS : KAPATAGAN_HOTSPOTS;
  const hotspotsRef = useRef(hotspots);
  hotspotsRef.current = hotspots;
  const showHotspotsRef = useRef(showHotspots);
  showHotspotsRef.current = showHotspots;

  const resetCamRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#EDF1F6");

    const w = container.clientWidth || 900;
    const h = container.clientHeight || 650;
    const camera = new THREE.PerspectiveCamera(35, w / h, 0.02, 20);
    const defaultCam = new THREE.Vector3(0.42, 0.36, 0.56);
    camera.position.copy(defaultCam);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(w, h);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.06;
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.minDistance = 0.25;
    controls.maxDistance = 1.6;
    controls.target.set(0, 0.16, 0);

    resetCamRef.current = () => {
      camera.position.copy(defaultCam);
      controls.target.set(0, 0.16, 0);
      controls.update();
    };

    // Bright industrial product studio lighting
    scene.add(new THREE.HemisphereLight(0xffffff, 0xcbd5e1, 1.15));
    const keyLight = new THREE.DirectionalLight(0xfffdf8, 1.55);
    keyLight.position.set(1.5, 2.5, 1.8);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(2048, 2048);
    keyLight.shadow.camera.near = 0.2;
    keyLight.shadow.camera.far = 8;
    const sd = 0.45;
    keyLight.shadow.camera.left = -sd;
    keyLight.shadow.camera.right = sd;
    keyLight.shadow.camera.top = sd;
    keyLight.shadow.camera.bottom = -sd;
    scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight(0xe0f2fe, 0.78);
    rimLight.position.set(-1.8, 1.4, -1.6);
    scene.add(rimLight);

    // Subtle Studio Plinth & floor grid
    const stageDisc = new THREE.Mesh(
      new THREE.CylinderGeometry(0.24, 0.25, 0.012, 64),
      new THREE.MeshStandardMaterial({ color: "#FFFFFF", roughness: 0.55 }),
    );
    stageDisc.position.y = -0.006;
    stageDisc.receiveShadow = true;
    scene.add(stageDisc);

    const gridHelper = new THREE.GridHelper(1.2, 24, 0xcbd5e1, 0xe2e8f0);
    gridHelper.position.y = -0.012;
    scene.add(gridHelper);

    let disposed = false;
    let activeModel: PreparedNodeModel | null = null;
    instantiateNodeModel(kind).then((m) => {
      if (disposed) return;
      activeModel = m;
      scene.add(m.root);
    });

    const clock = new THREE.Clock();
    const tmpV = new THREE.Vector3();
    const tmpBox = new THREE.Box3();
    let explodeSmooth = 0;
    let rafId = 0;

    const animate = () => {
      if (disposed) return;
      const dt = Math.min(0.05, clock.getDelta());
      const elapsed = clock.getElapsedTime();
      const params = liveParamsRef.current;

      const targetExp = params.exploded ? 1 : 0;
      explodeSmooth += (targetExp - explodeSmooth) * Math.min(1, dt * 8.5);

      if (activeModel) {
        animateNodeModel(activeModel, elapsed, explodeSmooth, {
          windSpeedMs: params.windSpeedMs,
          windDirDeg: params.windDirDeg,
          rainRateMmH: params.rainRateMmH,
          riverLevelM: params.riverLevelM,
        });
      }

      controls.update();
      renderer.render(scene, camera);

      const labelLayer = labelLayerRef.current;
      if (labelLayer) {
        const width = renderer.domElement.clientWidth;
        const height = renderer.domElement.clientHeight;
        const items = hotspotsRef.current;
        for (let i = 0; i < labelLayer.children.length; i++) {
          const el = labelLayer.children[i] as HTMLElement;
          const spot = items[i];
          if (!spot || !showHotspotsRef.current) {
            el.style.display = "none";
            continue;
          }
          const targetObj = activeModel?.root.getObjectByName(spot.anchorName);
          if (targetObj) {
            tmpBox.setFromObject(targetObj);
            tmpBox.getCenter(tmpV);
            tmpV.x += spot.offset[0];
            tmpV.y += spot.offset[1];
            tmpV.z += spot.offset[2];
          } else {
            tmpV.copy(spot.fallbackPos);
            tmpV.y += explodeSmooth * 0.07;
          }
          tmpV.project(camera);
          if (tmpV.z > 1 || tmpV.z < -1) {
            el.style.display = "none";
            continue;
          }
          const sx = (tmpV.x * 0.5 + 0.5) * width;
          const sy = (-tmpV.y * 0.5 + 0.5) * height;
          if (sx < 40 || sx > width - 40 || sy < 44 || sy > height - 48) {
            el.style.display = "none";
            continue;
          }
          el.style.display = "flex";
          el.style.transform = `translate3d(${sx.toFixed(1)}px, ${sy.toFixed(1)}px, 0) translate(-50%, -100%)`;
        }
      }

      rafId = requestAnimationFrame(animate);
    };
    animate();

    const ro = new ResizeObserver(() => {
      if (!container) return;
      const cw = container.clientWidth || 900;
      const ch = container.clientHeight || 650;
      camera.aspect = cw / ch;
      camera.updateProjectionMatrix();
      renderer.setSize(cw, ch);
    });
    ro.observe(container);

    return () => {
      disposed = true;
      cancelAnimationFrame(rafId);
      ro.disconnect();
      controls.dispose();
      renderer.dispose();
    };
  }, [kind]);

  return (
    <div className="flex-1 flex flex-col lg:flex-row overflow-hidden bg-[#EDF1F6]">
      {/* Clean Hardware Control Sidebar */}
      <aside className="w-full lg:w-[340px] bg-white border-b lg:border-b-0 lg:border-r border-slate-200 p-5 flex flex-col gap-5 shrink-0 overflow-y-auto">
        <div>
          <span className="text-[11px] font-medium text-teal-700 uppercase tracking-wider">
            Blender v3.0 Studio Asset
          </span>
          <h1 className="text-lg font-semibold text-slate-900 mt-0.5">
            Interactive 3D Node Twin
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Built directly on the `158×90×60 mm` IP65 box with BMP280 bays, 7× IR proximity modules, and zero LED Halo.
          </p>
        </div>

        {/* Model Selector */}
        <div>
          <label className="block text-[11px] font-medium text-slate-500 uppercase tracking-wide mb-1.5">
            Select Hardware Model
          </label>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => onChangeKind("bundok")}
              className={`p-2.5 rounded-xl border text-left transition-all cursor-pointer ${
                kind === "bundok"
                  ? "bg-blue-50/80 border-blue-600 text-blue-950"
                  : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
              }`}
            >
              <div className="text-xs font-semibold">Bundok Node</div>
              <div className="text-[10px] opacity-75 mt-0.5">Wind · Baybay · AC</div>
            </button>
            <button
              type="button"
              onClick={() => onChangeKind("kapatagan")}
              className={`p-2.5 rounded-xl border text-left transition-all cursor-pointer ${
                kind === "kapatagan"
                  ? "bg-teal-50/80 border-teal-700 text-teal-950"
                  : "bg-white border-slate-200 text-slate-700 hover:bg-slate-50"
              }`}
            >
              <div className="text-xs font-semibold">Kapatagan Node</div>
              <div className="text-[10px] opacity-75 mt-0.5">Rain · River · Eye</div>
            </button>
          </div>
        </div>

        {/* Inspection Modes */}
        <div className="space-y-2">
          <label className="block text-[11px] font-medium text-slate-500 uppercase tracking-wide">
            Assembly Inspection
          </label>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => setExploded((v) => !v)}
              className={`py-2 px-3 rounded-xl border text-xs font-medium flex items-center justify-center gap-1.5 cursor-pointer transition-colors ${
                exploded
                  ? "bg-slate-900 text-white border-slate-900"
                  : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
              }`}
            >
              <Layers className="w-3.5 h-3.5" />
              <span>{exploded ? "Exploded" : "Assembled"}</span>
            </button>
            <button
              type="button"
              onClick={() => setShowHotspots((v) => !v)}
              className={`py-2 px-3 rounded-xl border text-xs font-medium flex items-center justify-center gap-1.5 cursor-pointer transition-colors ${
                showHotspots
                  ? "bg-teal-700 text-white border-teal-700"
                  : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
              }`}
            >
              <Eye className="w-3.5 h-3.5" />
              <span>Hotspots</span>
            </button>
          </div>
        </div>

        {/* Live Telemetry vs Manual Bench Sliders */}
        <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-800 flex items-center gap-1.5">
              <Sliders className="w-3.5 h-3.5 text-teal-700" />
              <span>Mechanical Drive</span>
            </span>
            <button
              type="button"
              onClick={() => setUseBenchSliders((v) => !v)}
              className="text-[11px] font-medium text-teal-700 hover:text-teal-900 cursor-pointer"
            >
              {useBenchSliders ? "Use City Live" : "Bench Sliders"}
            </button>
          </div>

          {useBenchSliders ? (
            <div className="space-y-3 text-xs">
              {kind === "bundok" ? (
                <>
                  <SliderControl
                    label="Anemometer Speed"
                    valueText={`${manualWindMs.toFixed(1)} m/s`}
                    min={0}
                    max={30}
                    step={0.5}
                    value={manualWindMs}
                    onChange={setManualWindMs}
                  />
                  <SliderControl
                    label="Gray-Code Bearing"
                    valueText={`${manualWindDeg}°`}
                    min={0}
                    max={359}
                    step={1}
                    value={manualWindDeg}
                    onChange={setManualWindDeg}
                  />
                </>
              ) : (
                <>
                  <SliderControl
                    label="Tipping Rain Rate"
                    valueText={`${manualRainMmH.toFixed(0)} mm/h`}
                    min={0}
                    max={110}
                    step={1}
                    value={manualRainMmH}
                    onChange={setManualRainMmH}
                  />
                  <SliderControl
                    label="Ilog Column Level"
                    valueText={`${manualRiverM.toFixed(2)} m`}
                    min={0.3}
                    max={3.8}
                    step={0.05}
                    value={manualRiverM}
                    onChange={setManualRiverM}
                  />
                </>
              )}
            </div>
          ) : (
            <p className="text-[11px] text-slate-600 leading-relaxed">
              Synchronized to live Batangas City node{" "}
              <strong className="font-mono-num text-slate-900">
                {sampleNode?.spec.code}
              </strong>{" "}
              ({sampleNode?.spec.barangayName}). Switch to Bench Sliders to stress-test moving assemblies manually.
            </p>
          )}
        </div>

        {/* Component Highlights */}
        <div className="space-y-1.5 text-[11px] text-slate-600">
          <div className="font-semibold text-slate-800 flex items-center gap-1.5">
            <Box className="w-3.5 h-3.5 text-slate-500" />
            <span>3D Print Ready Integration</span>
          </div>
          <p className="leading-relaxed">
            Every visible collar, wind bar, dry bucket cartridge, TPU lid gasket, and internal electronics sled is watertight-verified in <span className="font-mono-num text-slate-800">3D_PRINT_READY/</span>.
          </p>
        </div>
      </aside>

      {/* Main 3D Interactive Studio Canvas */}
      <main className="relative flex-1 overflow-hidden">
        <div ref={containerRef} className="w-full h-full cursor-grab active:cursor-grabbing" />

        {/* Hotspot Overlays */}
        <div
          ref={labelLayerRef}
          className="pointer-events-none absolute inset-0 overflow-hidden"
        >
          {hotspots.map((spot, idx) => (
            <div
              key={spot.id}
              style={{ display: "none" }}
              className="absolute top-0 left-0 w-max flex-col items-start max-w-[210px] px-2.5 py-1.5 rounded-xl bg-white/92 backdrop-blur-xs border border-slate-200 shadow-xs"
            >
              <div className="flex items-center gap-1.5">
                <span className="w-4 h-4 rounded-full bg-teal-700 text-white text-[10px] font-semibold flex items-center justify-center shrink-0">
                  {idx + 1}
                </span>
                <span className="text-[11px] font-semibold text-slate-900 leading-tight">
                  {spot.title}
                </span>
              </div>
              <span className="text-[10px] text-slate-500 mt-0.5 leading-snug">
                {spot.spec}
              </span>
            </div>
          ))}
        </div>

        {/* Top-right Reset View Button */}
        <button
          type="button"
          onClick={() => resetCamRef.current?.()}
          className="absolute top-4 right-4 px-3 py-1.5 rounded-xl bg-white/90 hover:bg-white border border-slate-200 text-xs font-medium text-slate-700 flex items-center gap-1.5 shadow-xs cursor-pointer"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>Reset Camera</span>
        </button>

        {/* Bottom Studio Hint */}
        <div className="absolute bottom-4 left-4 px-3 py-1.5 rounded-xl bg-white/90 backdrop-blur-xs border border-slate-200 text-[11px] text-slate-600 shadow-xs">
          Drag to orbit · Scroll to zoom · Toggle <strong>Exploded</strong> to inspect internal 4-layer PCB &amp; 18650 cell
        </div>
      </main>
    </div>
  );
};

const SliderControl: React.FC<{
  label: string;
  valueText: string;
  min: number;
  max: number;
  step: number;
  value: number;
  onChange: (v: number) => void;
}> = ({ label, valueText, min, max, step, value, onChange }) => (
  <div>
    <div className="flex items-center justify-between mb-1">
      <span className="text-slate-600">{label}</span>
      <span className="font-mono-num font-semibold text-slate-900">{valueText}</span>
    </div>
    <input
      type="range"
      className="w-full clean-range"
      min={min}
      max={max}
      step={step}
      value={value}
      onChange={(e) => onChange(parseFloat(e.target.value))}
    />
  </div>
);
