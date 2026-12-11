import React, { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import {
  BARANGAY_BY_ID,
  CITY_BUILDINGS,
  CITY_NODES,
  elevMetersToSceneY,
  getElevationMeters,
  latLonToScene,
} from "../data/batangasCity";
import {
  PreparedNodeModel,
  animateNodeModel,
  instantiateNodeModel,
} from "../engine/modelLoader";
import { SimulationState } from "../engine/simulation";

interface CityDigitalTwin3DProps {
  sim: SimulationState;
  selectedNodeId: string | null;
  focusTarget: { x: number; z: number; key: number } | null;
  onSelectNode: (nodeId: string) => void;
  showModels: boolean;
  showHeatmap: boolean;
  showFlood: boolean;
  showWindFlow: boolean;
  showMeshLinks: boolean;
}

const PLANE_SIZE = 140;
const TERRAIN_SEGS = 160;
const FLOOD_TEX_SIZE = 256;

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

function lerpColor(out: THREE.Color, a: THREE.Color, b: THREE.Color, t: number): THREE.Color {
  out.r = a.r + (b.r - a.r) * t;
  out.g = a.g + (b.g - a.g) * t;
  out.b = a.b + (b.b - a.b) * t;
  return out;
}

// HRYVD Architectural Obsidian Monochrome Ramp + Singular Vermilion Attention Heat
const COL_SEABED = new THREE.Color("#030508");
const COL_COAST = new THREE.Color("#0b0c10");
const COL_URBAN = new THREE.Color("#13151b");
const COL_FOOTHILL = new THREE.Color("#1b1f26");
const COL_RIDGE = new THREE.Color("#262b32");
const COL_PEAK = new THREE.Color("#343b42");
const COL_EMBER = new THREE.Color("#6b1806");
const COL_VERMILION = new THREE.Color("#ff4014");
const COL_HOT = new THREE.Color("#ff6e30");

function riskHex(status: string): number {
  switch (status) {
    case "critical":
      return 0xff4014;
    case "elevated":
      return 0xff8a4c;
    case "watch":
      return 0xd4d4d8;
    default:
      return 0x629e68;
  }
}

export const CityDigitalTwin3D: React.FC<CityDigitalTwin3DProps> = ({
  sim,
  selectedNodeId,
  focusTarget,
  onSelectNode,
  showModels,
  showHeatmap,
  showFlood,
  showWindFlow,
  showMeshLinks,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const labelLayerRef = useRef<HTMLDivElement | null>(null);
  const [modelsReady, setModelsReady] = useState(false);

  const simRef = useRef(sim);
  simRef.current = sim;
  const selectedRef = useRef(selectedNodeId);
  selectedRef.current = selectedNodeId;
  const flagsRef = useRef({
    showModels,
    showHeatmap,
    showFlood,
    showWindFlow,
    showMeshLinks,
  });
  flagsRef.current = {
    showModels,
    showHeatmap,
    showFlood,
    showWindFlow,
    showMeshLinks,
  };
  const onSelectRef = useRef(onSelectNode);
  onSelectRef.current = onSelectNode;

  const sceneHandlesRef = useRef<{
    terrainGeo: THREE.PlaneGeometry;
    floodMesh: THREE.Mesh;
    floodCanvas: HTMLCanvasElement;
    floodTex: THREE.CanvasTexture;
    bayWaterMesh: THREE.Mesh;
    meshLinksGroup: THREE.Group;
    windMesh: THREE.LineSegments;
    arcMat: THREE.LineBasicMaterial;
    dotGeo: THREE.SphereGeometry;
    dotMat: THREE.MeshBasicMaterial;
    nodeRigMap: Map<
      string,
      {
        holder: THREE.Group;
        modelGroup: THREE.Group;
        pinMesh: THREE.Mesh;
        ringMesh: THREE.Mesh;
        prepared: PreparedNodeModel | null;
      }
    >;
    flyToGoal: { target: THREE.Vector3; camPos: THREE.Vector3 } | null;
    pulseObjects: Array<{ dot: THREE.Mesh; curve: THREE.QuadraticBezierCurve3; phase: number }>;
  } | null>(null);

  // Build obsidian WebGL scene once
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const prefersReducedMotion =
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
    const isCompact = window.innerWidth < 768;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#000000");
    scene.fog = new THREE.Fog("#000000", 120, 255);

    const w = container.clientWidth || 1000;
    const h = container.clientHeight || 700;
    const camera = new THREE.PerspectiveCamera(40, w / h, 0.3, 450);
    camera.position.set(-46, 52, 68);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(w, h);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.08;
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.minDistance = 16;
    controls.maxDistance = 145;
    controls.maxPolarAngle = Math.PI * 0.455;
    controls.target.set(-10, 1.2, 4);

    // High-contrast Lidar directional & obsidian rim lighting
    const hemiLight = new THREE.HemisphereLight(0x94a3b8, 0x040508, 0.85);
    scene.add(hemiLight);

    const sunLight = new THREE.DirectionalLight(0xf4f4f6, 1.72);
    sunLight.position.set(58, 92, 46);
    sunLight.castShadow = true;
    sunLight.shadow.mapSize.set(2048, 2048);
    sunLight.shadow.camera.near = 10;
    sunLight.shadow.camera.far = 260;
    const d = 78;
    sunLight.shadow.camera.left = -d;
    sunLight.shadow.camera.right = d;
    sunLight.shadow.camera.top = d;
    sunLight.shadow.camera.bottom = -d;
    sunLight.shadow.bias = -0.0005;
    scene.add(sunLight);

    const fillLight = new THREE.DirectionalLight(0xcbd5e1, 0.45);
    fillLight.position.set(-60, 40, -50);
    scene.add(fillLight);

    const accentRimLight = new THREE.DirectionalLight(0xff4014, 0.25);
    accentRimLight.position.set(42, 22, -62);
    scene.add(accentRimLight);

    // 1. Batangas City 3D Terrain Mesh
    const terrainGeo = new THREE.PlaneGeometry(
      PLANE_SIZE,
      PLANE_SIZE,
      TERRAIN_SEGS,
      TERRAIN_SEGS,
    );
    terrainGeo.rotateX(-Math.PI / 2);
    const tPos = terrainGeo.attributes.position as THREE.BufferAttribute;
    const tColors = new Float32Array(tPos.count * 3);
    for (let i = 0; i < tPos.count; i++) {
      const vx = tPos.getX(i);
      const vz = tPos.getZ(i);
      const elev = getElevationMeters(vx, vz);
      tPos.setY(i, elevMetersToSceneY(elev));
    }
    terrainGeo.setAttribute("color", new THREE.BufferAttribute(tColors, 3));
    terrainGeo.computeVertexNormals();

    const terrainMat = new THREE.MeshStandardMaterial({
      vertexColors: true,
      roughness: 0.85,
      metalness: 0.08,
    });
    const terrainMesh = new THREE.Mesh(terrainGeo, terrainMat);
    terrainMesh.receiveShadow = true;
    scene.add(terrainMesh);

    // Subtle obsidian slab skirt under map block
    const skirtGeo = new THREE.BoxGeometry(PLANE_SIZE + 0.6, 2.4, PLANE_SIZE + 0.6);
    const skirtMat = new THREE.MeshStandardMaterial({
      color: "#06070a",
      roughness: 0.85,
      metalness: 0.15,
    });
    const plinthBase = new THREE.Mesh(skirtGeo, skirtMat);
    plinthBase.position.y = -2.85;
    scene.add(plinthBase);

    // 2. Deep Glossy Obsidian Water Surface for Batangas Bay
    const bayWaterGeo = new THREE.PlaneGeometry(PLANE_SIZE, PLANE_SIZE, 1, 1);
    bayWaterGeo.rotateX(-Math.PI / 2);
    const bayWaterMat = new THREE.MeshStandardMaterial({
      color: "#050a0f",
      transparent: true,
      opacity: 0.88,
      roughness: 0.12,
      metalness: 0.35,
    });
    const bayWaterMesh = new THREE.Mesh(bayWaterGeo, bayWaterMat);
    bayWaterMesh.position.y = 0.02;
    scene.add(bayWaterMesh);

    // 3. Cool Silver-Ice Flood Surge Overlay Draped Over Dry Land
    const floodGeo = new THREE.PlaneGeometry(
      PLANE_SIZE,
      PLANE_SIZE,
      TERRAIN_SEGS,
      TERRAIN_SEGS,
    );
    floodGeo.rotateX(-Math.PI / 2);
    const fPos = floodGeo.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < fPos.count; i++) {
      const vx = fPos.getX(i);
      const vz = fPos.getZ(i);
      const elev = getElevationMeters(vx, vz);
      fPos.setY(i, elevMetersToSceneY(elev) + 0.06);
    }

    const floodCanvas = document.createElement("canvas");
    floodCanvas.width = FLOOD_TEX_SIZE;
    floodCanvas.height = FLOOD_TEX_SIZE;
    const floodTex = new THREE.CanvasTexture(floodCanvas);
    floodTex.minFilter = THREE.LinearFilter;
    floodTex.magFilter = THREE.LinearFilter;
    floodTex.generateMipmaps = false;

    const floodMat = new THREE.MeshBasicMaterial({
      map: floodTex,
      transparent: true,
      depthWrite: false,
      polygonOffset: true,
      polygonOffsetFactor: -1,
    });
    const floodMesh = new THREE.Mesh(floodGeo, floodMat);
    scene.add(floodMesh);

    // 4. High-Contrast Silver-White City Building Massing
    const boxGeo = new THREE.BoxGeometry(1, 1, 1);
    const bldgMat = new THREE.MeshStandardMaterial({
      color: "#d4d8e0",
      roughness: 0.52,
      metalness: 0.14,
    });
    const instancedBldgs = new THREE.InstancedMesh(
      boxGeo,
      bldgMat,
      CITY_BUILDINGS.length,
    );
    instancedBldgs.castShadow = true;
    instancedBldgs.receiveShadow = true;
    const dummy = new THREE.Object3D();
    CITY_BUILDINGS.forEach((b, i) => {
      const groundY = elevMetersToSceneY(getElevationMeters(b.x, b.z));
      dummy.position.set(b.x, groundY + b.h * 0.5, b.z);
      dummy.rotation.set(0, b.rotY, 0);
      dummy.scale.set(b.w, b.h, b.d);
      dummy.updateMatrix();
      instancedBldgs.setMatrixAt(i, dummy.matrix);
    });
    instancedBldgs.instanceMatrix.needsUpdate = true;
    scene.add(instancedBldgs);

    // Calumpang Bridge landmark spanning Poblacion <-> Pallocan West
    const bridgePt = latLonToScene(13.7544, 121.0642);
    const bridgeGeo = new THREE.BoxGeometry(4.4, 0.28, 1.3);
    const bridgeMat = new THREE.MeshStandardMaterial({
      color: "#2b303a",
      roughness: 0.45,
      metalness: 0.28,
    });
    const bridgeMesh = new THREE.Mesh(bridgeGeo, bridgeMat);
    bridgeMesh.position.set(bridgePt.x, 0.45, bridgePt.z);
    bridgeMesh.rotation.y = 0.42;
    bridgeMesh.castShadow = true;
    scene.add(bridgeMesh);

    // 5. Deployed Batangan Grid 3D Hardware Node Rigs
    const nodesContainer = new THREE.Group();
    scene.add(nodesContainer);

    const pickables: THREE.Object3D[] = [];
    const nodeRigMap = new Map<
      string,
      {
        holder: THREE.Group;
        modelGroup: THREE.Group;
        pinMesh: THREE.Mesh;
        ringMesh: THREE.Mesh;
        prepared: PreparedNodeModel | null;
      }
    >();

    const pedestalGeo = new THREE.CylinderGeometry(0.95, 1.15, 0.35, 24);
    const pedestalMat = new THREE.MeshStandardMaterial({
      color: "#121318",
      roughness: 0.42,
      metalness: 0.35,
    });
    const ringGeo = new THREE.RingGeometry(1.15, 1.65, 32);
    ringGeo.rotateX(-Math.PI / 2);
    const pinGeo = new THREE.CylinderGeometry(0.18, 0.55, 2.1, 16);
    const hitboxGeo = new THREE.SphereGeometry(2.3, 10, 10);
    const hitboxMat = new THREE.MeshBasicMaterial({ visible: false });

    for (const spec of CITY_NODES) {
      const groundY = elevMetersToSceneY(getElevationMeters(spec.x, spec.z));
      const holder = new THREE.Group();
      holder.position.set(spec.x, groundY + 0.08, spec.z);

      const ped = new THREE.Mesh(pedestalGeo, pedestalMat);
      ped.position.y = 0.175;
      ped.castShadow = true;
      holder.add(ped);

      const ringMat = new THREE.MeshBasicMaterial({
        color: spec.kind === "bundok" ? 0xd4d4d8 : 0x629e68,
        side: THREE.DoubleSide,
        transparent: true,
        opacity: 0.9,
      });
      const ringMesh = new THREE.Mesh(ringGeo, ringMat);
      ringMesh.position.y = 0.05;
      holder.add(ringMesh);

      const pinMat = new THREE.MeshStandardMaterial({
        color: spec.kind === "bundok" ? "#e4e4e7" : "#629e68",
        roughness: 0.35,
      });
      const pinMesh = new THREE.Mesh(pinGeo, pinMat);
      pinMesh.position.y = 1.25;
      pinMesh.castShadow = true;
      pinMesh.visible = false;
      holder.add(pinMesh);

      const modelGroup = new THREE.Group();
      modelGroup.position.y = 0.35;
      modelGroup.scale.setScalar(4.6);
      holder.add(modelGroup);

      const hitbox = new THREE.Mesh(hitboxGeo, hitboxMat);
      hitbox.position.y = 1.3;
      hitbox.userData.nodeId = spec.id;
      holder.add(hitbox);
      pickables.push(hitbox);

      nodesContainer.add(holder);
      nodeRigMap.set(spec.id, {
        holder,
        modelGroup,
        pinMesh,
        ringMesh,
        prepared: null,
      });
    }

    // Load Bundok & Kapatagan GLBs cleanly
    let disposed = false;
    Promise.all(
      CITY_NODES.map(async (spec) => {
        const prepared = await instantiateNodeModel(spec.kind);
        if (disposed) return;
        const rig = nodeRigMap.get(spec.id);
        if (rig) {
          rig.prepared = prepared;
          rig.modelGroup.add(prepared.root);
        }
      }),
    ).then(() => {
      if (!disposed) setModelsReady(true);
    });

    // 6. Telemetry Mesh Arcs, Wind Flow Lines & Living Obsidian Starfield
    const meshLinksGroup = new THREE.Group();
    scene.add(meshLinksGroup);

    const WIND_PARTICLES = 180;
    const windPositions = new Float32Array(WIND_PARTICLES * 6);
    const windSeeds = Array.from({ length: WIND_PARTICLES }, (_, i) => {
      const s1 = Math.sin(i * 78.233) * 43758.5453;
      const s2 = Math.sin(i * 19.913) * 19283.11;
      return {
        x: (s1 - Math.floor(s1) - 0.5) * 124,
        z: (s2 - Math.floor(s2) - 0.5) * 124,
        life: (i * 0.137) % 1,
      };
    });
    const windGeo = new THREE.BufferGeometry();
    windGeo.setAttribute("position", new THREE.BufferAttribute(windPositions, 3));
    const windMat = new THREE.LineBasicMaterial({
      color: "#e4e4e7",
      transparent: true,
      opacity: 0.42,
    });
    const windMesh = new THREE.LineSegments(windGeo, windMat);
    scene.add(windMesh);

    const STAR_COUNT = isCompact ? 650 : 1100;
    const starPositions = new Float32Array(STAR_COUNT * 3);
    const starColors = new Float32Array(STAR_COUNT * 3);
    for (let i = 0; i < STAR_COUNT; i++) {
      const s1 = Math.sin(i * 31.4159 + 0.7) * 53758.5453;
      const s2 = Math.sin(i * 91.113 + 2.1) * 18471.321;
      const s3 = Math.sin(i * 57.771 + 4.3) * 29183.117;
      const r1 = s1 - Math.floor(s1);
      const r2 = s2 - Math.floor(s2);
      const r3 = s3 - Math.floor(s3);

      starPositions[i * 3] = (r1 - 0.5) * 240;
      starPositions[i * 3 + 1] = 10 + r3 * 68;
      starPositions[i * 3 + 2] = (r2 - 0.5) * 240;

      if (i % 9 === 0) {
        starColors[i * 3] = 1.0;
        starColors[i * 3 + 1] = 0.25;
        starColors[i * 3 + 2] = 0.08;
      } else {
        const lum = 0.55 + r3 * 0.4;
        starColors[i * 3] = lum;
        starColors[i * 3 + 1] = lum;
        starColors[i * 3 + 2] = Math.min(1, lum + 0.04);
      }
    }
    const starsGeo = new THREE.BufferGeometry();
    starsGeo.setAttribute("position", new THREE.BufferAttribute(starPositions, 3));
    starsGeo.setAttribute("color", new THREE.BufferAttribute(starColors, 3));
    const starsMat = new THREE.PointsMaterial({
      size: 0.34,
      vertexColors: true,
      transparent: true,
      opacity: 0.62,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    const starField = new THREE.Points(starsGeo, starsMat);
    scene.add(starField);

    const arcMat = new THREE.LineBasicMaterial({
      color: "#629e68",
      transparent: true,
      opacity: 0.44,
    });
    const dotGeo = new THREE.SphereGeometry(0.28, 8, 8);
    const dotMat = new THREE.MeshBasicMaterial({ color: "#f4f4f6" });

    const handles = {
      terrainGeo,
      floodMesh,
      floodCanvas,
      floodTex,
      bayWaterMesh,
      meshLinksGroup,
      windMesh,
      arcMat,
      dotGeo,
      dotMat,
      nodeRigMap,
      flyToGoal: null as { target: THREE.Vector3; camPos: THREE.Vector3 } | null,
      pulseObjects: [] as Array<{
        dot: THREE.Mesh;
        curve: THREE.QuadraticBezierCurve3;
        phase: number;
      }>,
    };
    sceneHandlesRef.current = handles;

    const onControlStart = () => {
      handles.flyToGoal = null;
    };
    controls.addEventListener("start", onControlStart);

    const raycaster = new THREE.Raycaster();
    const ptrDown = { x: 0, y: 0 };
    const onPointerDown = (e: PointerEvent) => {
      ptrDown.x = e.clientX;
      ptrDown.y = e.clientY;
    };
    const onPointerUp = (e: PointerEvent) => {
      const moved = Math.hypot(e.clientX - ptrDown.x, e.clientY - ptrDown.y);
      if (moved > 6) return;
      const rect = renderer.domElement.getBoundingClientRect();
      const ndc = new THREE.Vector2(
        ((e.clientX - rect.left) / rect.width) * 2 - 1,
        -((e.clientY - rect.top) / rect.height) * 2 + 1,
      );
      raycaster.setFromCamera(ndc, camera);
      const hits = raycaster.intersectObjects(pickables, false);
      const hitVisible = hits.find((hit) => hit.object.parent?.visible);
      if (hitVisible?.object.userData.nodeId) {
        onSelectRef.current(hitVisible.object.userData.nodeId);
      }
    };
    renderer.domElement.addEventListener("pointerdown", onPointerDown);
    renderer.domElement.addEventListener("pointerup", onPointerUp);

    const clock = new THREE.Clock();
    const tmpV = new THREE.Vector3();
    let rafId = 0;

    const animate = () => {
      if (disposed) return;
      const dt = Math.min(0.05, clock.getDelta());
      const elapsed = clock.getElapsedTime();
      const curSim = simRef.current;
      const flags = flagsRef.current;

      if (!prefersReducedMotion) {
        starField.rotation.y = elapsed * 0.008;
      }

      if (handles.flyToGoal) {
        camera.position.lerp(handles.flyToGoal.camPos, 0.08);
        controls.target.lerp(handles.flyToGoal.target, 0.1);
        if (
          camera.position.distanceTo(handles.flyToGoal.camPos) < 0.25 &&
          controls.target.distanceTo(handles.flyToGoal.target) < 0.15
        ) {
          handles.flyToGoal = null;
        }
      }

      const activeById = new Map(curSim.activeNodes.map((n) => [n.spec.id, n]));
      handles.nodeRigMap.forEach((rig, id) => {
        const t = activeById.get(id);
        rig.holder.visible = Boolean(t);
        if (!t) return;

        rig.modelGroup.visible = flags.showModels;
        rig.pinMesh.visible = !flags.showModels;

        const isSel = selectedRef.current === id;
        const pulse = isSel ? 1.28 + 0.16 * Math.sin(elapsed * 4.5) : 1.0;
        rig.ringMesh.scale.setScalar(pulse);
        (rig.ringMesh.material as THREE.MeshBasicMaterial).color.setHex(
          isSel ? 0xffffff : riskHex(t.status),
        );

        if (rig.prepared && flags.showModels) {
          animateNodeModel(rig.prepared, elapsed, 0, {
            windSpeedMs: t.windSpeedMs,
            windDirDeg: t.windDirDeg,
            rainRateMmH: t.rainRateMmH,
            riverLevelM: t.riverLevelM,
          });
        }
      });

      handles.meshLinksGroup.visible = flags.showMeshLinks;
      if (flags.showMeshLinks) {
        for (const p of handles.pulseObjects) {
          const u = (elapsed * 0.42 + p.phase) % 1;
          p.curve.getPoint(u, tmpV);
          p.dot.position.copy(tmpV);
        }
      }

      handles.windMesh.visible = flags.showWindFlow;
      if (flags.showWindFlow) {
        const wAttr = windGeo.attributes.position as THREE.BufferAttribute;
        for (let i = 0; i < WIND_PARTICLES; i++) {
          const seed = windSeeds[i];
          const wVec = curSim.sampleWindVector(seed.x, seed.z);
          seed.x += wVec.vx * dt * 0.9;
          seed.z += wVec.vz * dt * 0.9;
          if (seed.x < -64) seed.x += 128;
          if (seed.x > 64) seed.x -= 128;
          if (seed.z < -64) seed.z += 128;
          if (seed.z > 64) seed.z -= 128;

          const baseY = elevMetersToSceneY(getElevationMeters(seed.x, seed.z)) + 4.2;
          const tailFactor = 0.24;
          wAttr.setXYZ(i * 2, seed.x, baseY, seed.z);
          wAttr.setXYZ(
            i * 2 + 1,
            seed.x - wVec.vx * tailFactor,
            baseY,
            seed.z - wVec.vz * tailFactor,
          );
        }
        wAttr.needsUpdate = true;
      }

      controls.update();
      renderer.render(scene, camera);

      const labelLayer = labelLayerRef.current;
      if (labelLayer) {
        const width = renderer.domElement.clientWidth;
        const height = renderer.domElement.clientHeight;
        const children = labelLayer.children;
        const topZones = curSim.barangays.slice(0, 6);
        for (let i = 0; i < children.length; i++) {
          const el = children[i] as HTMLElement;
          const zoneItem = topZones[i];
          if (!zoneItem) {
            el.style.display = "none";
            continue;
          }
          const gy = elevMetersToSceneY(zoneItem.zone.baseElevationM) + 2.6;
          tmpV.set(zoneItem.zone.x, gy, zoneItem.zone.z);
          tmpV.project(camera);
          if (tmpV.z > 1 || tmpV.z < -1) {
            el.style.display = "none";
            continue;
          }
          const sx = (tmpV.x * 0.5 + 0.5) * width;
          const sy = (-tmpV.y * 0.5 + 0.5) * height;
          if (sx < 44 || sx > width - 44 || sy < 72 || sy > height - 58) {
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
      const cw = container.clientWidth || 1000;
      const ch = container.clientHeight || 700;
      camera.aspect = cw / ch;
      camera.updateProjectionMatrix();
      renderer.setSize(cw, ch);
    });
    ro.observe(container);

    return () => {
      disposed = true;
      cancelAnimationFrame(rafId);
      ro.disconnect();
      controls.removeEventListener("start", onControlStart);
      renderer.domElement.removeEventListener("pointerdown", onPointerDown);
      renderer.domElement.removeEventListener("pointerup", onPointerUp);
      terrainGeo.dispose();
      terrainMat.dispose();
      skirtGeo.dispose();
      skirtMat.dispose();
      bayWaterGeo.dispose();
      bayWaterMat.dispose();
      boxGeo.dispose();
      bldgMat.dispose();
      bridgeGeo.dispose();
      bridgeMat.dispose();
      pedestalGeo.dispose();
      pedestalMat.dispose();
      ringGeo.dispose();
      pinGeo.dispose();
      hitboxGeo.dispose();
      hitboxMat.dispose();
      windGeo.dispose();
      windMat.dispose();
      starsGeo.dispose();
      starsMat.dispose();
      floodTex.dispose();
      floodGeo.dispose();
      floodMat.dispose();
      arcMat.dispose();
      dotGeo.dispose();
      dotMat.dispose();
      controls.dispose();
      renderer.dispose();
    };
  }, []);

  // Update vertex colors (obsidian topography + #FF4014 attention heatmap), flood surge, & mesh links
  useEffect(() => {
    const handles = sceneHandlesRef.current;
    if (!handles) return;

    const tPos = handles.terrainGeo.attributes.position as THREE.BufferAttribute;
    const tCol = handles.terrainGeo.attributes.color as THREE.BufferAttribute;
    const tmpC = new THREE.Color();
    const heatTmp = new THREE.Color();

    for (let i = 0; i < tPos.count; i++) {
      const vx = tPos.getX(i);
      const vz = tPos.getZ(i);
      const elev = getElevationMeters(vx, vz);

      if (elev < 0) {
        tmpC.copy(COL_SEABED);
      } else if (elev < 4) {
        lerpColor(tmpC, COL_COAST, COL_URBAN, elev / 4);
      } else if (elev < 35) {
        lerpColor(tmpC, COL_URBAN, COL_FOOTHILL, (elev - 4) / 31);
      } else if (elev < 140) {
        lerpColor(tmpC, COL_FOOTHILL, COL_RIDGE, (elev - 35) / 105);
      } else {
        lerpColor(tmpC, COL_RIDGE, COL_PEAK, Math.min(1, (elev - 140) / 160));
      }

      if (elev > 0 && Math.floor(elev / 18) % 2 === 1) {
        tmpC.multiplyScalar(0.92);
      }

      if (showHeatmap && elev >= 0) {
        const risk = sim.sampleAttentionRisk(vx, vz);
        if (risk > 0.28) {
          const heatT = Math.min(1, (risk - 0.28) / 0.65);
          if (heatT < 0.55) {
            lerpColor(heatTmp, COL_EMBER, COL_VERMILION, heatT / 0.55);
          } else {
            lerpColor(heatTmp, COL_VERMILION, COL_HOT, (heatT - 0.55) / 0.45);
          }
          lerpColor(tmpC, tmpC, heatTmp, 0.28 + heatT * 0.64);
        }
      }

      tCol.setXYZ(i, tmpC.r, tmpC.g, tmpC.b);
    }
    tCol.needsUpdate = true;

    handles.bayWaterMesh.position.y =
      0.02 + Math.min(0.055, sim.bayWaterLevelM * 0.035);
    handles.floodMesh.visible = showFlood;
    if (showFlood) {
      const ctx = handles.floodCanvas.getContext("2d");
      if (ctx) {
        const img = ctx.createImageData(FLOOD_TEX_SIZE, FLOOD_TEX_SIZE);
        const data = img.data;
        for (let py = 0; py < FLOOD_TEX_SIZE; py++) {
          const vz = (py / (FLOOD_TEX_SIZE - 1) - 0.5) * PLANE_SIZE;
          for (let px = 0; px < FLOOD_TEX_SIZE; px++) {
            const vx = (px / (FLOOD_TEX_SIZE - 1) - 0.5) * PLANE_SIZE;
            const depth = sim.sampleFloodDepthM(vx, vz);
            const alphaFactor = smoothstep(0.16, 1.25, depth);
            const idx = (py * FLOOD_TEX_SIZE + px) * 4;
            if (alphaFactor <= 0.01) {
              data[idx + 3] = 0;
            } else {
              // Cool translucent silver-ice surge sheet
              const deepT = smoothstep(0.35, 1.35, depth);
              data[idx] = Math.round(216 - deepT * 60);
              data[idx + 1] = Math.round(236 - deepT * 35);
              data[idx + 2] = Math.round(248 - deepT * 16);
              data[idx + 3] = Math.round(alphaFactor * 145);
            }
          }
        }
        ctx.putImageData(img, 0, 0);
        handles.floodTex.needsUpdate = true;
      }
    }

    while (handles.meshLinksGroup.children.length > 0) {
      const ch = handles.meshLinksGroup.children[0];
      handles.meshLinksGroup.remove(ch);
      if (ch instanceof THREE.Line) {
        ch.geometry.dispose();
      }
    }
    handles.pulseObjects = [];
    const activeMap = new Map(sim.activeNodes.map((n) => [n.spec.id, n]));
    const gateway = activeMap.get("BG-KAP-01");
    const { arcMat, dotGeo, dotMat } = handles;

    sim.activeNodes.forEach((n, idx) => {
      if (!n.spec.uplinkTargetId) return;
      const target = activeMap.get(n.spec.uplinkTargetId) ?? gateway;
      if (!target || target.spec.id === n.spec.id) return;

      const yA = elevMetersToSceneY(getElevationMeters(n.spec.x, n.spec.z)) + 1.8;
      const yB =
        elevMetersToSceneY(getElevationMeters(target.spec.x, target.spec.z)) + 1.8;
      const pA = new THREE.Vector3(n.spec.x, yA, n.spec.z);
      const pB = new THREE.Vector3(target.spec.x, yB, target.spec.z);
      const mid = pA.clone().add(pB).multiplyScalar(0.5);
      mid.y += 4.2 + pA.distanceTo(pB) * 0.12;

      const curve = new THREE.QuadraticBezierCurve3(pA, mid, pB);
      const pts = curve.getPoints(18);
      const lineGeo = new THREE.BufferGeometry().setFromPoints(pts);
      const line = new THREE.Line(lineGeo, arcMat);
      handles.meshLinksGroup.add(line);

      const dot = new THREE.Mesh(dotGeo, dotMat);
      handles.meshLinksGroup.add(dot);
      handles.pulseObjects.push({ dot, curve, phase: (idx * 0.19) % 1 });
    });
  }, [sim, showHeatmap, showFlood]);

  useEffect(() => {
    const handles = sceneHandlesRef.current;
    if (!handles || !focusTarget) return;
    const gy = elevMetersToSceneY(getElevationMeters(focusTarget.x, focusTarget.z));
    const target = new THREE.Vector3(focusTarget.x, gy + 1.0, focusTarget.z);
    const camPos = new THREE.Vector3(
      focusTarget.x - 16,
      gy + 19,
      focusTarget.z + 24,
    );
    handles.flyToGoal = { target, camPos };
  }, [focusTarget]);

  const topSix = sim.barangays.slice(0, 6);

  return (
    <div className="relative w-full h-full overflow-hidden select-none bg-black">
      <div ref={containerRef} className="w-full h-full cursor-grab active:cursor-grabbing" />

      {/* Optical Liquid-Glass Projected Barangay Micro-Badges */}
      <div
        ref={labelLayerRef}
        className="pointer-events-none absolute inset-0 overflow-hidden"
      >
        {topSix.map((b) => {
          const isCritical = b.riskLevel === "critical";
          const isElevated = b.riskLevel === "elevated";
          return (
            <div
              key={b.zone.id}
              style={{ display: "none" }}
              className="liquid-lens--subtle absolute top-0 left-0 w-max items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-mono-num uppercase tracking-wider whitespace-nowrap text-[#f4f4f6]"
            >
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  isCritical
                    ? "bg-[#FF4014] animate-pulse"
                    : isElevated
                      ? "bg-[#ff8a4c]"
                      : "bg-[#629e68]"
                }`}
              />
              <span>{b.zone.name.replace("Brgy. ", "")}</span>
              <span className={isCritical ? "text-[#FF4014] font-semibold" : "text-[#8a8a93]"}>
                {b.riskScore}
              </span>
            </div>
          );
        })}
      </div>

      {/* Subtle Loading Pill while GLBs hydrate */}
      {!modelsReady && (
        <div className="liquid-lens frame-cross absolute top-20 left-1/2 -translate-x-1/2 px-3.5 py-1.5 rounded-full font-mono-num text-[10px] uppercase tracking-wider text-[#f4f4f6]">
          HYDRATING BUNDOK &amp; KAPATAGAN GLB TWINS...
        </div>
      )}

      {/* Selected Node Tag bottom-right */}
      {selectedNodeId && (
        <div className="hidden md:flex liquid-lens--subtle frame-cross absolute bottom-16 right-4 px-3 py-1.5 rounded-lg text-[10px] font-mono-num uppercase tracking-wider text-[#8a8a93] items-center gap-2">
          <span className="w-1.5 h-1.5 rounded-full bg-[#FF4014]" />
          <span className="font-semibold text-[#f4f4f6]">{selectedNodeId}</span>
          <span>//</span>
          <span>
            {BARANGAY_BY_ID[
              CITY_NODES.find((n) => n.id === selectedNodeId)?.barangayId ?? ""
            ]?.name ?? "Batangas City"}
          </span>
        </div>
      )}
    </div>
  );
};
