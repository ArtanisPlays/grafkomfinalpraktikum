import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

import { registerAnimator, markDynamic } from "./animation.js";
import { pathOf, tagProcedural, zoneOf } from "./zones.js";

// Load the finished packages directly. Only legacy comparison modes need
// procedural zone removal (?model=prosedural or ?tanpa=WA,KD).
export const PACKAGES = [
  { zone: "WA", file: "wing-a.glb", label: "Wing A" },
  { zone: "WB", file: "wing-b.glb", label: "Wing B, tangga, mezanin" },
  { zone: "KD", file: "kedai.glb", label: "Kedai" },
  { zone: "MP", file: "mebel-properti.glb", label: "Mebel dan properti" },
];

/** Bahan bercahaya yang intensitasnya mengikuti jam (sama dengan registrasi aslinya). */
const NIGHT_GLOWS = {
  // three_name -> [warna emissive asli, siang, malam]
  lampEmissive: [0xffe9bd, 0.04, 3.4], // materials.js
  floodLens: [0xfff3da, 0.03, 7], // details.js
  screen: [0x9fc4ee, 0.45, 1.1], // details.js
  tube: [0xf4f8ff, 2.4, 4.2], // stallClutter.js
  // nama material .glb (bahan yang dinamai dari teksturnya atau dibuat di Blender)
  KD_mat_fridge_front: [0xffffff, 0, 0], // stallClutter.js fridgeGlow
  MP_mat_lampu_neon: [0xffe9bd, 0.04, 3.4], // sama dengan lampEmissive
};

const ANISOTROPY = 8;

function wanted() {
  const q = new URLSearchParams(window.location.search);
  if (q.get("model") === "prosedural") return [];
  const skip = new Set((q.get("tanpa") || "").toUpperCase().split(",").filter(Boolean));
  return PACKAGES.filter((p) => !skip.has(p.zone));
}

/** Never substitute a procedural building for a failed network request. */
export function loadBlenderModels() {
  const loader = new GLTFLoader();
  const base = import.meta.env.BASE_URL;
  const jobs = wanted().map((p) =>
    loader
      .loadAsync(`${base}models/${p.file}`)
      .then((gltf) => [p.zone, gltf])
      .catch((cause) => {
        throw new Error(`Gagal memuat ${p.label} (${p.file}).`, { cause });
      }),
  );
  return Promise.all(jobs).then(Object.fromEntries);
}

/** Lepas mesh prosedural yang zonanya digantikan .glb. Objek dinamis (grup) tetap ada. */
function removeReplaced(roots, zones) {
  const box = new THREE.Box3();
  const c = new THREE.Vector3();
  const doomed = [];
  const tally = {};
  for (const root of roots) {
    root.traverse((o) => {
      if (!o.isMesh) return;
      const geo = o.geometry;
      if (!geo.boundingBox) geo.computeBoundingBox();
      box.copy(geo.boundingBox).applyMatrix4(o.matrixWorld).getCenter(c);
      const zone = zoneOf(pathOf(o), [c.x, c.y, c.z], o.userData);
      if (!zones.has(zone)) return;
      doomed.push(o);
      tally[zone] = (tally[zone] || 0) + 1;
    });
  }
  for (const o of doomed) {
    o.removeFromParent();
    o.geometry.dispose();
  }
  return tally;
}

function prepareMaterial(m, registerNightGlow) {
  const x = m.userData || {};
  if (x.env_map_intensity !== undefined) m.envMapIntensity = x.env_map_intensity;
  if (x.decal) {
    // stiker, noda, dan lakban menempel di permukaan lain (geomUtils.decalMaterial)
    m.polygonOffset = true;
    m.polygonOffsetFactor = -3;
    m.polygonOffsetUnits = -3;
  }
  for (const key of ["map", "normalMap", "roughnessMap", "emissiveMap"]) {
    if (m[key]) m[key].anisotropy = ANISOTROPY;
  }
  const glow = NIGHT_GLOWS[x.three_name] || NIGHT_GLOWS[m.name];
  if (glow && registerNightGlow) {
    m.emissive.setHex(glow[0]);
    m.userData.unique = true; // jangan disatukan dengan bahan lain saat batching
    registerNightGlow(m, glow[1], glow[2]);
  }
}

function prepareScene(zone, root, registerNightGlow) {
  root.name = `Blender_${zone}`;
  const seen = new Set();
  root.traverse((o) => {
    if (o.userData.dynamic) markDynamic(o);
    if (o.name.endsWith("_anchor")) markDynamic(o);
    if (!o.isMesh) return;
    const m = o.material;
    if (!seen.has(m)) {
      seen.add(m);
      prepareMaterial(m, registerNightGlow);
    }
    const decal = !!m.userData.decal;
    o.castShadow = !m.transparent && !decal;
    o.receiveShadow = true;
    if (decal) o.renderOrder = m.userData.three_name === "tape" ? 2 : 1;
  });
}

// Drive the existing pivots directly, using the original animation curves.
function animate(gltfs) {
  let count = 0;
  const panel = gltfs.WA?.scene.getObjectByName("WA_panel_plafon_lepas");
  if (panel) {
    markDynamic(panel);
    registerAnimator((time) => {
      panel.rotation.x = 0.2 + Math.sin(time * 0.9) * 0.035 + Math.sin(time * 2.3 + 1) * 0.012;
      panel.rotation.z = 0.07 + Math.sin(time * 0.6 + 2) * 0.012;
    });
    count++;
  }
  gltfs.WB?.scene.traverse((o) => {
    const m = /^WB_kipas_(\d+)_(kepala|baling)$/.exec(o.name);
    if (!m) return;
    markDynamic(o);
    const phase = (Number(m[1]) - 1) * 1.9;
    registerAnimator((time) => {
      if (m[2] === "kepala") o.rotation.y = Math.sin(time * 0.55 + phase) * 0.62;
      else o.rotation.z = -time * 21;
    });
    count++;
  });

  if (gltfs.MP) {
    // Kucing asrama (props.js buildCat): napas pelan dan sesekali menoleh. Kepala .glb
    // berpivot di leher dengan rotasi nol pada pose diam, jadi hanya bagian geraknya dipakai.
    const cat = gltfs.MP.scene.getObjectByName("MP_kucing");
    const head = gltfs.MP.scene.getObjectByName("MP_kucing_kepala");
    if (cat && head) {
      markDynamic(cat);
      registerAnimator((time) => {
        // aslinya hanya torso yang mengembang 2,2 %; di sini seluruh badan (termasuk
        // kepala) ikut berskala, jadi amplitudonya dikecilkan
        cat.scale.y = 1 + Math.sin(time * 1.7) * 0.013;
        const glance = Math.sin(time * 0.21) * Math.sin(time * 0.13 + 1.3);
        head.rotation.y = glance * 0.42;
        head.rotation.x = Math.sin(time * 0.31 + 2.0) * 0.05;
      });
      count++;
    }
  }
  return count;
}

/**
 * Pasang .glb yang sudah dimuat ke worldGroup dan lepas geometri prosedural yang digantikannya.
 * roots: { building, furniture, stalls, props, details, stallClutter }.
 */
export function applyBlenderModels({ worldGroup, roots, spec, gltfs, registerNightGlow }) {
  const zones = new Set(Object.keys(gltfs));
  const stats = { packages: [...zones], removed: {}, animated: 0 };
  if (!zones.size) return stats;

  if (roots.building) tagProcedural(roots, spec);
  worldGroup.updateMatrixWorld(true);
  const list = Object.values(roots);
  stats.removed = removeReplaced(list, zones);

  for (const [zone, gltf] of Object.entries(gltfs)) {
    prepareScene(zone, gltf.scene, registerNightGlow);
    worldGroup.add(gltf.scene);
  }
  stats.animated = animate(gltfs);
  console.info("[model] .glb dipasang:", stats);
  return stats;
}
