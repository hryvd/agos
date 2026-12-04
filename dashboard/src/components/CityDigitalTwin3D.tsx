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

const COL_SEABED = new THREE.Color("#88AFC2");
const COL_COAST = new THREE.Color("#E7EAEF");
const COL_URBAN = new THREE.Color("#F1F4F8");
const COL_FOOTHILL = new THREE.Color("#DCE7D8");
const COL_RIDGE = new THREE.Color("#A8C2A4");
const COL_PEAK = new THREE.Color("#7E9D80");
const COL_AMBER = new THREE.Color("#F59E0B");
const COL_CORAL = new THREE.Color("#E11D48");

function riskHex(status: string): number {
  switch (status) {
    case "critical":
      return 0xe11d48;
    case "elevated":
      return 0xd97706;
    case "watch":
      return 0x0284c7;
    default:
      return 0x0f766e;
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

  // Store imperative scene handles for state updates without recreating WebGL context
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

  // Build WebGL scene once
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#EAEFF5");
    scene.fog = new THREE.Fog("#EAEFF5", 135, 270);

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
    renderer.toneMappingExposure = 1.04;
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.minDistance = 16;
    controls.maxDistance = 145;
    controls.maxPolarAngle = Math.PI * 0.455;
    controls.target.set(-10, 1.2, 4);

    // Clean daylight studio + sun lighting
    const hemiLight = new THREE.HemisphereLight(0xf8fafc, 0xcbd5e1, 1.15);
    scene.add(hemiLight);

    const sunLight = new THREE.DirectionalLight(0xfffbeb, 1.45);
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

    const fillLight = new THREE.DirectionalLight(0xe0f2fe, 0.52);
    fillLight.position.set(-60, 40, -50);
    scene.add(fillLight);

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
      roughness: 0.88,
      metalness: 0.02,
    });
    const terrainMesh = new THREE.Mesh(terrainGeo, terrainMat);
    terrainMesh.receiveShadow = true;
    scene.add(terrainMesh);

    // Subtle civic plinth skirt under the 140x140 map block
    const skirtMat = new THREE.MeshStandardMaterial({
      color: "#CBD5E1",
      roughness: 0.8,
    });
    const plinthBase = new THREE.Mesh(
      new THREE.BoxGeometry(PLANE_SIZE + 0.6, 2.4, PLANE_SIZE + 0.6),
      skirtMat,
    );
    plinthBase.position.y = -2.85;
    scene.add(plinthBase);

    // 2. Batangas Bay & Calumpang Water Surface
    const bayWaterGeo = new THREE.PlaneGeometry(PLANE_SIZE, PLANE_SIZE, 1, 1);
    bayWaterGeo.rotateX(-Math.PI / 2);
    const bayWaterMat = new THREE.MeshStandardMaterial({
      color: "#4EAED1",
      transparent: true,
      opacity: 0.72,
      roughness: 0.14,
      metalness: 0.08,
    });
    const bayWaterMesh = new THREE.Mesh(bayWaterGeo, bayWaterMat);
    bayWaterMesh.position.y = 0.02;
    scene.add(bayWaterMesh);

    // 3. Smooth Bilinear Flood Surge Overlay Draped Cleanly Over Dry Terrain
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

    // 4. Architectural City Building Massing (Instanced)
    const boxGeo = new THREE.BoxGeometry(1, 1, 1);
    const bldgMat = new THREE.MeshStandardMaterial({
      color: "#FFFFFF",
      roughness: 0.72,
      metalness: 0.04,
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
    const bridgeMesh = new THREE.Mesh(
      new THREE.BoxGeometry(4.4, 0.28, 1.3),
      new THREE.MeshStandardMaterial({ color: "#94A3B8", roughness: 0.55 }),
    );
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
      color: "#E2E8F0",
      roughness: 0.45,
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
        color: spec.kind === "bundok" ? 0x2563eb : 0x0f766e,
        side: THREE.DoubleSide,
        transparent: true,
        opacity: 0.85,
      });
      const ringMesh = new THREE.Mesh(ringGeo, ringMat);
      ringMesh.position.y = 0.05;
      holder.add(ringMesh);

      const pinMat = new THREE.MeshStandardMaterial({
        color: spec.kind === "bundok" ? "#2563EB" : "#0F766E",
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

    // Asynchronously load real Bundok & Kapatagan GLBs and clone into node rigs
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

    // 6. Telemetry Mesh Arcs & Wind Flow Lines
    const meshLinksGroup = new THREE.Group();
    scene.add(meshLinksGroup);

    const WIND_PARTICLES = 180;
    const windPositions = new Float32Array(WIND_PARTICLES * 6);
    const windSeeds = Array.from({ length: WIND_PARTICLES }, (_, i) => {
      const s1 = Math.sin(i * 78.233) * 43758.5453;
      const s2 = Math.sin(i * 19.913) * 19283.11;
      return {
        x: ((s1 - Math.floor(s1)) - 0.5) * 124,
        z: ((s2 - Math.floor(s2)) - 0.5) * 124,
        life: ((i * 0.137) % 1),
      };
    });
    const windGeo = new THREE.BufferGeometry();
    windGeo.setAttribute("position", new THREE.BufferAttribute(windPositions, 3));
    const windMat = new THREE.LineBasicMaterial({
      color: "#475569",
      transparent: true,
      opacity: 0.42,
    });
    const windMesh = new THREE.LineSegments(windGeo, windMat);
    scene.add(windMesh);

    const arcMat = new THREE.LineBasicMaterial({
      color: "#0F766E",
      transparent: true,
      opacity: 0.42,
    });
    const dotGeo = new THREE.SphereGeometry(0.28, 8, 8);
    const dotMat = new THREE.MeshBasicMaterial({ color: "#0D9488" });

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

    // Stop camera fly-to if user drags manually
    const onControlStart = () => {
      handles.flyToGoal = null;
    };
    controls.addEventListener("start", onControlStart);

    // Click picking on nodes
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

    // Animation loop + projected HTML label updater
    const clock = new THREE.Clock();
    const tmpV = new THREE.Vector3();
    let rafId = 0;

    const animate = () => {
      if (disposed) return;
      const dt = Math.min(0.05, clock.getDelta());
      const elapsed = clock.getElapsedTime();
      const curSim = simRef.current;
      const flags = flagsRef.current;

      // Camera smooth fly-to when user clicks barangay or node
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

      // Animate active GLB models on the city map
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
          isSel ? 0x0f172a : riskHex(t.status),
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

      // Animate telemetry pulse packets riding ESP-NOW / LoRa arcs
      handles.meshLinksGroup.visible = flags.showMeshLinks;
      if (flags.showMeshLinks) {
        for (const p of handles.pulseObjects) {
          const u = (elapsed * 0.42 + p.phase) % 1;
          p.curve.getPoint(u, tmpV);
          p.dot.position.copy(tmpV);
        }
      }

      // Animate clean wind streamlines above Batangas City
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

      // Project crisp HTML badge labels for Top 6 priority barangays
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

  // Update vertex colors (topo + AI heatmap), dynamic flood water mesh, and mesh links when sim state changes
  useEffect(() => {
    const handles = sceneHandlesRef.current;
    if (!handles) return;

    // 1. Update terrain heatmap vertex colors
    const tPos = handles.terrainGeo.attributes.position as THREE.BufferAttribute;
    const tCol = handles.terrainGeo.attributes.color as THREE.BufferAttribute;
    const tmpC = new THREE.Color();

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

      // Subtle architectural contour step shading every 18 m
      if (elev > 0 && Math.floor(elev / 18) % 2 === 1) {
        tmpC.multiplyScalar(0.97);
      }

      // Blend Deep Learning Attention Heatmap cleanly on land
      if (showHeatmap && elev >= 0) {
        const risk = sim.sampleAttentionRisk(vx, vz);
        if (risk > 0.28) {
          const heatT = Math.min(1, (risk - 0.28) / 0.65);
          const heatColor =
            heatT < 0.55
              ? lerpColor(new THREE.Color(), COL_AMBER, COL_CORAL, heatT * 0.45)
              : lerpColor(
                  new THREE.Color(),
                  COL_AMBER,
                  COL_CORAL,
                  0.25 + (heatT - 0.55) * 1.65,
                );
          lerpColor(tmpC, tmpC, heatColor, 0.18 + heatT * 0.52);
        }
      }

      tCol.setXYZ(i, tmpC.r, tmpC.g, tmpC.b);
    }
    tCol.needsUpdate = true;

    // 2. Keep Batangas Bay & Calumpang channel strictly in ocean/riverbed (y < 0.08 << dry land y >= 0.307)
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
              // Crisp shallow sky -> deeper flood cobalt gradient
              const deepT = smoothstep(0.35, 1.35, depth);
              data[idx] = Math.round(14 - deepT * 10);
              data[idx + 1] = Math.round(165 - deepT * 45);
              data[idx + 2] = Math.round(233 - deepT * 28);
              data[idx + 3] = Math.round(alphaFactor * 168);
            }
          }
        }
        ctx.putImageData(img, 0, 0);
        handles.floodTex.needsUpdate = true;
      }
    }

    // 3. Rebuild ESP-NOW / LoRa parabolic arcs matching active gridScale (2 | 12 | 32)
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

  // Smooth camera focus when selecting a node or clicking a barangay in the UI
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
    <div className="relative w-full h-full overflow-hidden select-none">
      <div ref={containerRef} className="w-full h-full cursor-grab active:cursor-grabbing" />

      {/* Crisp Projected Barangay Risk Labels */}
      <div
        ref={labelLayerRef}
        className="pointer-events-none absolute inset-0 overflow-hidden"
      >
        {topSix.map((b) => {
          const isHot = b.riskLevel === "critical" || b.riskLevel === "elevated";
          return (
            <div
              key={b.zone.id}
              style={{ display: "none" }}
              className={`absolute top-0 left-0 w-max items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-medium shadow-xs border backdrop-blur-xs whitespace-nowrap ${
                b.riskLevel === "critical"
                  ? "bg-white/92 text-rose-700 border-rose-300"
                  : isHot
                    ? "bg-white/92 text-amber-800 border-amber-300"
                    : "bg-white/88 text-slate-700 border-slate-200"
              }`}
            >
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  b.riskLevel === "critical"
                    ? "bg-rose-600"
                    : isHot
                      ? "bg-amber-500"
                      : "bg-teal-600"
                }`}
              />
              <span>{b.zone.name.replace("Brgy. ", "")}</span>
              <span className="font-mono-num text-[10px] opacity-80">
                {b.riskScore}
              </span>
            </div>
          );
        })}
      </div>

      {/* Subtle Loading Pill while GLBs hydrate */}
      {!modelsReady && (
        <div className="absolute top-20 left-1/2 -translate-x-1/2 px-3 py-1.5 rounded-full bg-white/90 border border-slate-200 text-xs text-slate-600 shadow-xs">
          Loading 3D Bundok &amp; Kapatagan CAD twins...
        </div>
      )}

      {/* Selected Barangay Quick Tag bottom-right of viewport */}
      {selectedNodeId && (
        <div className="hidden md:flex absolute bottom-16 right-4 px-3 py-1.5 rounded-lg bg-white/90 backdrop-blur-sm border border-slate-200 text-[11px] text-slate-600 shadow-xs items-center gap-2">
          <span className="font-semibold text-slate-900">{selectedNodeId}</span>
          <span>·</span>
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
