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
  usePivotOrigin?: boolean;
  offset: [number, number, number];
  fallbackPos: THREE.Vector3;
}

const BUNDOK_HOTSPOTS: HotspotItem[] = [
  {
    id: "vane",
    title: "4× TCRT5000 Gray-Code Vane",
    spec: "16-sector optical disc (0.8 mm 2-color swap) · Zero reed/magnet",
    anchorName: "Bundok_VanePivot",
    usePivotOrigin: true,
    offset: [0, 0.095, 0],
    fallbackPos: new THREE.Vector3(-0.11, 0.25, 0.0),
  },
  {
    id: "anemo",
    title: "1× TCRT5000 Anemometer",
    spec: "8-stripe IR pulse tach · 3×8×4 mm stainless bearings",
    anchorName: "Bundok_AnemoPivot",
    usePivotOrigin: true,
    offset: [0, 0.078, 0],
    fallbackPos: new THREE.Vector3(0.09, 0.24, 0.0),
  },
  {
    id: "bmp",
    title: "Bosch BMP280 + Baybay Lounge",
    spec: "Louvered collar bay (I²C 0x76) + isolated DHT22 / MQ135",
    anchorName: "B_Collar",
    offset: [0, 0.015, 0],
    fallbackPos: new THREE.Vector3(0.0, 0.095, -0.048),
  },
  {
    id: "box",
    title: "158×90×60 IP65 Box + 2mm TPU",
    spec: "38-Pin ESP32 7×9 cm Perfboard / 4-Layer PCB · Halo-free LED",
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
    usePivotOrigin: true,
    offset: [0, 0.045, 0],
    fallbackPos: new THREE.Vector3(0.0, 0.16, 0.04),
  },
  {
    id: "ilog",
    title: "Ilog Ultrasonic + BMP280 Cap",
    spec: "AJ-SR04M / JSN-SR04T in Ø75 mm clear tube · Local BMP280 c(T)",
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

    const prefersReducedMotion =
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#000000");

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
    renderer.toneMappingExposure = 1.12;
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

    // High-contrast obsidian product studio lighting
    scene.add(new THREE.HemisphereLight(0xd4d4d8, 0x050507, 1.05));
    const keyLight = new THREE.DirectionalLight(0xf8fafc, 1.85);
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

    const coolRim = new THREE.DirectionalLight(0xe2e8f0, 0.85);
    coolRim.position.set(-1.8, 1.4, -1.6);
    scene.add(coolRim);

    const vermilionRim = new THREE.DirectionalLight(0xff4014, 0.35);
    vermilionRim.position.set(1.2, 0.7, -1.9);
    scene.add(vermilionRim);

    // Dark obsidian anodized studio plinth & minimal calibration rings
    const stageGeo = new THREE.CylinderGeometry(0.24, 0.25, 0.012, 64);
    const stageMat = new THREE.MeshStandardMaterial({
      color: "#09090d",
      roughness: 0.34,
      metalness: 0.42,
    });
    const stageDisc = new THREE.Mesh(stageGeo, stageMat);
    stageDisc.position.y = -0.006;
    stageDisc.receiveShadow = true;
    scene.add(stageDisc);

    const ringGeos: THREE.BufferGeometry[] = [];
    const ringMat = new THREE.LineBasicMaterial({
      color: 0x23252d,
      transparent: true,
      opacity: 0.85,
    });
    for (const rad of [0.28, 0.42, 0.56]) {
      const pts: THREE.Vector3[] = [];
      for (let i = 0; i < 96; i++) {
        const a = (i / 96) * Math.PI * 2;
        pts.push(new THREE.Vector3(Math.cos(a) * rad, -0.01, Math.sin(a) * rad));
      }
      const rGeo = new THREE.BufferGeometry().setFromPoints(pts);
      ringGeos.push(rGeo);
      scene.add(new THREE.LineLoop(rGeo, ringMat));
    }

    // Living obsidian particle field (88% ice-white + 12% #FF4014 sparks)
    const PARTICLE_COUNT = 700;
    const pPositions = new Float32Array(PARTICLE_COUNT * 3);
    const pColors = new Float32Array(PARTICLE_COUNT * 3);
    for (let i = 0; i < PARTICLE_COUNT; i++) {
      const s1 = Math.sin(i * 12.9898 + 1.2) * 43758.5453;
      const s2 = Math.sin(i * 78.233 + 3.4) * 28471.321;
      const s3 = Math.sin(i * 45.164 + 7.8) * 19283.117;
      const r1 = s1 - Math.floor(s1);
      const r2 = s2 - Math.floor(s2);
      const r3 = s3 - Math.floor(s3);

      const radius = 0.38 + r1 * 0.88;
      const theta = r2 * Math.PI * 2;
      const y = -0.05 + r3 * 0.72;

      pPositions[i * 3] = Math.cos(theta) * radius;
      pPositions[i * 3 + 1] = y;
      pPositions[i * 3 + 2] = Math.sin(theta) * radius;

      const isAccent = i % 9 === 0;
      if (isAccent) {
        pColors[i * 3] = 1.0;
        pColors[i * 3 + 1] = 0.25;
        pColors[i * 3 + 2] = 0.08;
      } else {
        const lum = 0.68 + r3 * 0.28;
        pColors[i * 3] = lum;
        pColors[i * 3 + 1] = lum;
        pColors[i * 3 + 2] = lum + 0.03;
      }
    }
    const particlesGeo = new THREE.BufferGeometry();
    particlesGeo.setAttribute("position", new THREE.BufferAttribute(pPositions, 3));
    particlesGeo.setAttribute("color", new THREE.BufferAttribute(pColors, 3));
    const particlesMat = new THREE.PointsMaterial({
      size: 0.0085,
      vertexColors: true,
      transparent: true,
      opacity: 0.55,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    const particleCloud = new THREE.Points(particlesGeo, particlesMat);
    scene.add(particleCloud);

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

      if (!prefersReducedMotion) {
        particleCloud.rotation.y = elapsed * 0.028;
      }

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
            if (spot.usePivotOrigin) {
              // Anchor to exact spin-axis pivot origin so spinning rotors never orbit the label
              targetObj.updateWorldMatrix(true, false);
              targetObj.getWorldPosition(tmpV);
            } else {
              tmpBox.setFromObject(targetObj);
              tmpBox.getCenter(tmpV);
            }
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
      stageGeo.dispose();
      stageMat.dispose();
      ringGeos.forEach((g) => g.dispose());
      ringMat.dispose();
      particlesGeo.dispose();
      particlesMat.dispose();
      controls.dispose();
      renderer.dispose();
    };
  }, [kind]);

  return (
    <div className="flex-1 flex flex-col lg:flex-row overflow-hidden bg-black">
      {/* Obsidian Hardware Control Sidebar */}
      <aside className="w-full lg:w-[344px] bg-black border-b lg:border-b-0 lg:border-r border-white/[0.06] p-5 flex flex-col gap-5 shrink-0 overflow-y-auto hero-rise">
        <div>
          <div className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-[#FF4014]" />
            <span className="micro-label text-[10px] text-[#8a8a93]">
              03 // BLENDER v3.0 STUDIO TWIN
            </span>
          </div>
          <h1 className="font-display text-lg font-semibold text-[#f4f4f6] mt-1.5 tracking-tight">
            Interactive 3D Node Twin
          </h1>
          <p className="text-xs text-[#8a8a93] mt-1 leading-relaxed">
            Built directly on the <span className="font-mono-num text-[#f4f4f6]">158×90×60 mm</span> IP65 box with BMP280 bays, 7× IR proximity modules, and zero LED Halo.
          </p>
        </div>

        <div className="section-divider" />

        {/* Model Selector */}
        <div>
          <label className="block micro-label text-[10px] text-[#5c5c64] mb-2">
            Select Hardware Unit
          </label>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => onChangeKind("bundok")}
              className={`liquid-lens--subtle liquid-lens--interactive p-3 rounded-xl text-left ${
                kind === "bundok" ? "frame-cross text-[#f4f4f6]" : "text-[#8a8a93]"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-display text-xs font-semibold text-[#f4f4f6]">
                  Bundok Node
                </span>
                {kind === "bundok" && (
                  <span className="w-1.5 h-1.5 rounded-full bg-[#FF4014]" />
                )}
              </div>
              <div className="font-mono-num text-[10px] text-[#8a8a93] mt-1">
                WIND · BAYBAY · AC
              </div>
            </button>
            <button
              type="button"
              onClick={() => onChangeKind("kapatagan")}
              className={`liquid-lens--subtle liquid-lens--interactive p-3 rounded-xl text-left ${
                kind === "kapatagan" ? "frame-cross text-[#f4f4f6]" : "text-[#8a8a93]"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-display text-xs font-semibold text-[#f4f4f6]">
                  Kapatagan Node
                </span>
                {kind === "kapatagan" && (
                  <span className="w-1.5 h-1.5 rounded-full bg-[#FF4014]" />
                )}
              </div>
              <div className="font-mono-num text-[10px] text-[#8a8a93] mt-1">
                RAIN · RIVER · EYE
              </div>
            </button>
          </div>
        </div>

        {/* Assembly Inspection Modes */}
        <div>
          <label className="block micro-label text-[10px] text-[#5c5c64] mb-2">
            Assembly Inspection
          </label>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => setExploded((v) => !v)}
              className={`liquid-lens--subtle liquid-lens--interactive py-2 px-3 rounded-xl text-xs font-mono-num uppercase tracking-wider flex items-center justify-center gap-1.5 ${
                exploded ? "frame-cross text-[#f4f4f6]" : "text-[#8a8a93]"
              }`}
            >
              <Layers className={`w-3.5 h-3.5 ${exploded ? "text-[#FF4014]" : "text-[#8a8a93]"}`} />
              <span>{exploded ? "Exploded" : "Assembled"}</span>
            </button>
            <button
              type="button"
              onClick={() => setShowHotspots((v) => !v)}
              className={`liquid-lens--subtle liquid-lens--interactive py-2 px-3 rounded-xl text-xs font-mono-num uppercase tracking-wider flex items-center justify-center gap-1.5 ${
                showHotspots ? "frame-cross text-[#f4f4f6]" : "text-[#8a8a93]"
              }`}
            >
              <Eye className={`w-3.5 h-3.5 ${showHotspots ? "text-[#FF4014]" : "text-[#8a8a93]"}`} />
              <span>Hotspots</span>
            </button>
          </div>
        </div>

        {/* Mechanical Drive Controls */}
        <div className="liquid-lens--subtle frame-cross p-3.5 rounded-xl space-y-3">
          <div className="flex items-center justify-between">
            <span className="micro-label text-[10px] text-[#f4f4f6] flex items-center gap-1.5">
              <Sliders className="w-3.5 h-3.5 text-[#FF4014]" />
              <span>Mechanical Drive</span>
            </span>
            <button
              type="button"
              onClick={() => setUseBenchSliders((v) => !v)}
              className="font-mono-num text-[10px] uppercase tracking-wider text-[#FF4014] hover:text-white cursor-pointer transition-colors"
            >
              {useBenchSliders ? "City Live" : "Bench Sliders"}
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
            <p className="text-[11px] text-[#8a8a93] leading-relaxed">
              Synced to telemetry stream{" "}
              <strong className="font-mono-num text-[#f4f4f6]">
                {sampleNode?.spec.code}
              </strong>{" "}
              ({sampleNode?.spec.barangayName}). Switch to Bench Sliders to stress-test moving pivots manually.
            </p>
          )}
        </div>

        <div className="section-divider" />

        {/* Print Pack Reference */}
        <div className="space-y-1.5 text-[11px] text-[#8a8a93]">
          <div className="micro-label text-[10px] text-[#f4f4f6] flex items-center gap-1.5">
            <Box className="w-3.5 h-3.5 text-[#8a8a93]" />
            <span>33 Watertight STLs Ready</span>
          </div>
          <p className="leading-relaxed">
            Collars, wind crossbar, dry bucket cartridge, TPU lid gaskets, and sled fit inside{" "}
            <span className="font-mono-num text-[#f4f4f6]">3D_PRINT_READY/</span>.
          </p>
        </div>
      </aside>

      {/* Main 3D Interactive Obsidian Studio Canvas */}
      <main className="relative flex-1 overflow-hidden bg-black">
        <div ref={containerRef} className="w-full h-full cursor-grab active:cursor-grabbing" />

        {/* Gather-Style Optical Liquid-Glass Hotspot Callouts */}
        <div
          ref={labelLayerRef}
          className="pointer-events-none absolute inset-0 overflow-hidden"
        >
          {hotspots.map((spot, idx) => (
            <div
              key={spot.id}
              data-hotspot-id={spot.id}
              style={{ display: "none" }}
              className="liquid-lens frame-cross absolute top-0 left-0 w-max flex-col items-start max-w-[228px] px-3 py-2 rounded-xl"
            >
              <div className="flex items-center gap-1.5">
                <span className="font-mono-num text-[10px] font-semibold text-[#FF4014] shrink-0">
                  0{idx + 1}
                </span>
                <span className="text-[11px] font-display font-semibold text-[#f4f4f6] leading-tight">
                  {spot.title}
                </span>
              </div>
              <span className="text-[10px] text-[#8a8a93] mt-0.5 leading-snug">
                {spot.spec}
              </span>
            </div>
          ))}
        </div>

        {/* Top-right Reset View Button */}
        <button
          type="button"
          onClick={() => resetCamRef.current?.()}
          className="liquid-lens liquid-lens--interactive frame-cross absolute top-4 right-4 px-3 py-1.5 rounded-xl font-mono-num text-[11px] uppercase tracking-wider text-[#f4f4f6] flex items-center gap-1.5"
        >
          <RotateCcw className="w-3.5 h-3.5 text-[#FF4014]" />
          <span>Reset Camera</span>
        </button>

        {/* Bottom Studio Hint */}
        <div className="liquid-lens--subtle absolute bottom-4 left-4 px-3 py-1.5 rounded-xl font-mono-num text-[10px] uppercase tracking-wider text-[#8a8a93]">
          DRAG ORBIT · SCROLL ZOOM · TOGGLE <span className="text-[#f4f4f6]">EXPLODED</span> TO INSPECT INTERNALS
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
    <div className="flex items-center justify-between mb-1.5">
      <span className="text-[#8a8a93]">{label}</span>
      <span className="font-mono-num font-semibold text-[#f4f4f6]">{valueText}</span>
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
