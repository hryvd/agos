import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import type { NodeKind } from "../data/batangasCity";

export interface PreparedNodeModel {
  root: THREE.Group;
  vanePivot: THREE.Object3D | null;
  anemoPivot: THREE.Object3D | null;
  bucketPivot: THREE.Object3D | null;
  waterColumn: THREE.Object3D | null;
  explodeOffsets: Array<{ obj: THREE.Object3D; baseY: number; deltaY: number }>;
}

const loader = new GLTFLoader();
const templateCache: Partial<Record<NodeKind, Promise<THREE.Group>>> = {};

const BUNDOK_EXPLODE_Y: Record<string, number> = {
  Bundok_VanePivot: 0.145,
  Bundok_AnemoPivot: 0.145,
  B_WindTop: 0.195,
  B_WindBot: 0.105,
  B_TCRT_0: 0.105,
  B_TCRT_90: 0.105,
  B_TCRT_180: 0.105,
  B_TCRT_270: 0.105,
  B_TCRT_SPD: 0.105,
  B_Collar: 0.068,
  B_Nameplate: 0.068,
  Plug_0_0: 0.095,
  Plug_0_1: 0.095,
  Plug_1_0: 0.095,
  Plug_1_1: 0.095,
  B_Gasket: 0.044,
  B_Tray: 0.022,
  CorePCB_98x68: 0.036,
  ESP32_S3_Shield: 0.036,
  USB_C_Port: 0.036,
  Cell_18650: 0.036,
};

const KAPATAGAN_EXPLODE_Y: Record<string, number> = {
  K_DebrisScreen: 0.23,
  K_Funnel: 0.19,
  K_IlogCap: 0.125,
  JSN_SR04T: 0.125,
  K_Sleeve: 0.135,
  K_AcrylicWindow: 0.135,
  K_Nameplate: 0.135,
  Kapatagan_BucketPivot: 0.095,
  K_ProxCartridge: 0.072,
  K_TCRT_RAIN_L: 0.072,
  K_TCRT_RAIN_R: 0.072,
  K_Legs: 0.065,
  K_Collar: 0.045,
  K_Gasket: 0.028,
  K_Tray: 0.015,
  CorePCB_98x68: 0.026,
  ESP32_S3_Shield: 0.026,
  USB_C_Port: 0.026,
  Cell_18650: 0.026,
  BulkCap_470uF: 0.026,
};

function normalizeMaterial(mat: THREE.Material): void {
  const std = mat as THREE.MeshStandardMaterial;
  const name = (mat.name || "").toLowerCase();
  if (name.includes("clear_acrylic")) {
    std.color.setRGB(0.86, 0.94, 0.98);
    std.transparent = true;
    std.opacity = 0.24;
    std.roughness = 0.08;
    std.metalness = 0.05;
    std.depthWrite = false;
    std.side = THREE.DoubleSide;
    std.needsUpdate = true;
  } else if (name.includes("river_water")) {
    std.color.setRGB(0.06, 0.65, 0.86);
    std.transparent = true;
    std.opacity = 0.64;
    std.roughness = 0.12;
    std.metalness = 0.05;
    std.depthWrite = false;
    std.side = THREE.DoubleSide;
    std.needsUpdate = true;
  } else if (name.includes("pcb_emerald")) {
    std.color.setRGB(0.05, 0.44, 0.24);
    std.roughness = 0.35;
  } else if (name.includes("white_petg")) {
    std.roughness = 0.38;
  } else if (name.includes("ip65_abs_grey")) {
    std.roughness = 0.55;
  }
}

export function loadNodeTemplate(kind: NodeKind): Promise<THREE.Group> {
  if (!templateCache[kind]) {
    const url =
      kind === "bundok"
        ? "/models/bundok_node_v3.glb"
        : "/models/kapatagan_node_v3.glb";
    templateCache[kind] = new Promise<THREE.Group>((resolve, reject) => {
      loader.load(
        url,
        (gltf) => {
          const group = gltf.scene;
          const seenMats = new Set<THREE.Material>();
          group.traverse((obj) => {
            const mesh = obj as THREE.Mesh;
            if (mesh.isMesh) {
              mesh.castShadow = true;
              mesh.receiveShadow = true;
              const mats = Array.isArray(mesh.material)
                ? mesh.material
                : [mesh.material];
              for (const m of mats) {
                if (m && !seenMats.has(m)) {
                  seenMats.add(m);
                  normalizeMaterial(m);
                }
              }
            }
          });
          // Shift so model bottom sits squarely on y=0 and X/Z centered nicely
          group.updateMatrixWorld(true);
          const box = new THREE.Box3().setFromObject(group);
          const center = box.getCenter(new THREE.Vector3());
          group.position.set(-center.x, -box.min.y, -center.z);
          const wrapper = new THREE.Group();
          wrapper.name = `${kind}_template`;
          wrapper.add(group);
          wrapper.updateMatrixWorld(true);
          resolve(wrapper);
        },
        undefined,
        (err) => reject(err),
      );
    });
  }
  return templateCache[kind]!;
}

export async function instantiateNodeModel(kind: NodeKind): Promise<PreparedNodeModel> {
  const tmpl = await loadNodeTemplate(kind);
  const root = tmpl.clone(true);

  const explodeMap = kind === "bundok" ? BUNDOK_EXPLODE_Y : KAPATAGAN_EXPLODE_Y;
  const explodeOffsets: PreparedNodeModel["explodeOffsets"] = [];

  root.traverse((obj) => {
    const cleanName = obj.name.replace(/\.\d+$/, "");
    const deltaY = explodeMap[obj.name] ?? explodeMap[cleanName];
    if (typeof deltaY === "number" && obj.parent) {
      // Skip child objects if their parent pivot already moves (avoids double explosion)
      const parentClean = obj.parent.name.replace(/\.\d+$/, "");
      if (!explodeMap[obj.parent.name] && !explodeMap[parentClean]) {
        explodeOffsets.push({
          obj,
          baseY: obj.position.y,
          deltaY,
        });
      }
    }
  });

  return {
    root,
    vanePivot: root.getObjectByName("Bundok_VanePivot") ?? null,
    anemoPivot: root.getObjectByName("Bundok_AnemoPivot") ?? null,
    bucketPivot: root.getObjectByName("Kapatagan_BucketPivot") ?? null,
    waterColumn: root.getObjectByName("K_WaterColumn") ?? null,
    explodeOffsets,
  };
}

/** Smoothly animate v3.0 mechanical parts according to wind/rain/river telemetry & explode fraction. */
export function animateNodeModel(
  model: PreparedNodeModel,
  elapsedSec: number,
  explodeFactor: number,
  params: {
    windSpeedMs: number;
    windDirDeg: number;
    rainRateMmH: number;
    riverLevelM: number;
  },
): void {
  // Smooth exploded stack offset
  for (const item of model.explodeOffsets) {
    item.obj.position.y = item.baseY + item.deltaY * explodeFactor;
  }

  // Bundok wind vane (Gray-code bearing yaw) + anemometer cups (proportional spin)
  if (model.vanePivot) {
    const targetRad =
      (params.windDirDeg * Math.PI) / 180 +
      Math.sin(elapsedSec * 1.4) * 0.045;
    model.vanePivot.rotation.y = targetRad;
  }
  if (model.anemoPivot) {
    const omega = 0.6 + params.windSpeedMs * 0.42;
    model.anemoPivot.rotation.y = elapsedSec * omega;
  }

  // Kapatagan dry rear-wing tipping bucket (+/- 6 deg = 0.105 rad) + Ilog river level scaling
  if (model.bucketPivot) {
    if (params.rainRateMmH <= 0.5) {
      model.bucketPivot.rotation.z = 0.105; // resting latched on one proximity wing
    } else {
      const freq = 0.35 + Math.min(2.6, params.rainRateMmH * 0.025);
      // Square-smoothed rocker motion matching real bistable tipping bucket
      const s = Math.sin(elapsedSec * freq * Math.PI);
      const shaped = Math.tanh(s * 3.8);
      model.bucketPivot.rotation.z = shaped * 0.105;
    }
  }
  if (model.waterColumn) {
    const normalized = Math.max(0.12, Math.min(2.6, params.riverLevelM / 1.55));
    model.waterColumn.scale.y = normalized;
  }
}
