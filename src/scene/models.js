import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

import { registerAnimator, markDynamic } from "./animation.js";
import { pathOf, tagProcedural, zoneOf } from "./zones.js";

/**
 * Model Blender (public/models/*.glb) menggantikan geometri prosedural per paket.
 *
 * Alurnya:
 *  1. Keempat .glb dimuat paralel saat boot dimulai (loadBlenderModels).
 *  2. Setelah builder prosedural selesai, setiap mesh prosedural diberi zona dengan aturan
 *     yang sama seperti saat model dibuat (zones.js). Mesh milik paket yang .glb-nya berhasil
 *     dimuat dilepas dari scene. Bila sebuah .glb gagal dimuat, versi prosedurnya tetap tampil.
 *  3. Properti yang tidak dibawa glTF dipulihkan dari extras material (envMapIntensity,
 *     polygonOffset stiker/noda, renderOrder), lalu bayangan dan cahaya malam didaftarkan.
 *  4. Node dinamis .glb (panel plafon lepas, kepala dan baling-baling kipas, kepala kucing)
 *     digerakkan dengan rumus yang sama seperti aslinya.
 *
 * URL:  ?model=prosedural  -> tanpa .glb sama sekali (pembanding)
 *       ?tanpa=WA,KD       -> paket tertentu tetap prosedural
 */

export const PACKAGES = [
  { zone: "WA", file: "wing-a.glb", label: "Wing A" },
  { zone: "WB", file: "wing-b.glb", label: "Wing B, tangga, mezanin" },
  { zone: "KD", file: "kedai.glb", label: "Kedai" },
  { zone: "MP", file: "mebel-properti.glb", label: "Mebel dan properti" }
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
  MP_mat_lampu_neon: [0xffe9bd, 0.04, 3.4] // sama dengan lampEmissive
};

const ANISOTROPY = 8;

function wanted() {
  const q = new URLSearchParams(window.location.search);
  if (q.get("model") === "prosedural") return [];
  const skip = new Set((q.get("tanpa") || "").toUpperCase().split(",").filter(Boolean));
  return PACKAGES.filter((p) => !skip.has(p.zone));
}

/** Mulai memuat semua .glb; hasilnya { zone: gltf } untuk yang berhasil. */
export function loadBlenderModels() {
  const loader = new GLTFLoader();
  const base = import.meta.env.BASE_URL;
  const jobs = wanted().map((p) =>
    loader
      .loadAsync(`${base}models/${p.file}`)
      .then((gltf) => [p.zone, gltf])
      .catch((err) => {
        console.warn(`[model] ${p.file} gagal dimuat, ${p.label} tetap prosedural:`, err);
        return null;
      })
  );
  return Promise.all(jobs).then((list) => Object.fromEntries(list.filter(Boolean)));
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

/** Salin rotasi node prosedural (yang tetap dianimasikan builder aslinya) ke node .glb. */
function followProcedural(pairs) {
  const live = pairs.filter(([src, dst]) => src && dst);
  if (!live.length) return 0;
  registerAnimator(() => {
    for (const [src, dst] of live) dst.rotation.copy(src.rotation);
  });
  return live.length;
}

function animate(gltfs, roots) {
  const procedural = new Map();
  for (const r of roots) {
    r.traverse((o) => {
      if (o.name) procedural.set(o.name, o);
    });
  }
  const pairs = [];
  let count = 0;
  if (gltfs.WA) {
    pairs.push([procedural.get("SkylightHangingPanel"), gltfs.WA.scene.getObjectByName("WA_panel_plafon_lepas")]);
  }
  if (gltfs.WB) {
    gltfs.WB.scene.traverse((o) => {
      const m = /^WB_kipas_(\d+)_(kepala|baling)$/.exec(o.name);
      if (m) pairs.push([procedural.get(`WallFan_${m[1]}_${m[2] === "kepala" ? "head" : "rotor"}`), o]);
    });
  }
  count += followProcedural(pairs);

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

  tagProcedural(roots, spec);
  worldGroup.updateMatrixWorld(true);
  const list = Object.values(roots);
  stats.removed = removeReplaced(list, zones);

  for (const [zone, gltf] of Object.entries(gltfs)) {
    prepareScene(zone, gltf.scene, registerNightGlow);
    worldGroup.add(gltf.scene);
  }
  stats.animated = animate(gltfs, list);
  console.info("[model] .glb dipasang:", stats);
  return stats;
}
