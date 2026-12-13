import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { clone as cloneSkinned } from "three/examples/jsm/utils/SkeletonUtils.js";

import { registerAnimator, markDynamic } from "./animation.js";

/**
 * Orang realistis dari Blender (public/models/orang.glb, paket OR_, MakeHuman/MPFB, aset CC0).
 *
 * people.js tetap membangun dan memose figur prosedural seperti biasa; posenya (sila, duduk di
 * bangku, berdiri melayani, berjalan) menjadi "kerangka penggerak". Modul ini lalu:
 *  1. memilih varian .glb yang cocok untuk tiap figur (pria/wanita berhijab, rok, celemek),
 *  2. mewarnai baju, celana, rok, hijab, dan celemek dengan warna figur aslinya,
 *  3. mengarahkan tulang rig .glb mengikuti arah segmen tubuh figur prosedural,
 *  4. untuk figur diam: menghitung skinning sekali di CPU lalu menyimpan hasilnya sebagai mesh
 *     biasa, sehingga ikut digabung mergeStaticMeshes; untuk pejalan kaki: SkinnedMesh hidup
 *     yang diarahkan ulang setiap frame.
 * Mesh badan prosedural dilepas; barang yang menempel di sendi (ponsel, tas) tetap ada.
 *
 * URL:  ?orang=prosedural  -> tetap memakai figur prosedural
 */

const FILE = "orang.glb";
const MALE_CASUAL = ["pria_kaos", "pria_polo"];
const MALE_FORMAL = ["pria_kemeja", "pria_kantor"];
const ALPHA_PARTS = new Set(["rambut", "alis", "bulu_mata"]);

export function loadPeopleModel() {
  const q = new URLSearchParams(window.location.search);
  if (q.get("orang") === "prosedural" || q.get("model") === "prosedural") return Promise.resolve(null);
  return new GLTFLoader()
    .loadAsync(`${import.meta.env.BASE_URL}models/${FILE}`)
    .catch((err) => {
      console.warn(`[orang] ${FILE} gagal dimuat, orang tetap prosedural:`, err);
      return null;
    });
}

/* ------------------------------------------------------------------ */
/* Varian dan warna                                                    */
/* ------------------------------------------------------------------ */

function pickVariant(opts, index) {
  if (opts.apron != null) return opts.hijab != null ? "penjual_wanita" : "penjual_pria";
  if (opts.hijab != null) return opts.skirt ? "wanita_rok" : "wanita_celana";
  const list = opts.longSleeve ? MALE_FORMAL : MALE_CASUAL;
  return list[index % list.length];
}

const _materialCache = new Map();

/** Bahan abu-abu .glb diwarnai: warna linear target dibagi rata-rata tekstur abu-abunya. */
function tintedMaterial(src, hex, strength = 1) {
  const key = `${src.uuid}|${hex}|${strength}`;
  let m = _materialCache.get(key);
  if (m) return m;
  m = src.clone();
  const mean = src.userData.warna_rata || [0.6, 0.6, 0.6];
  const target = new THREE.Color(hex);
  const ratio = [target.r / mean[0], target.g / mean[1], target.b / mean[2]].map((v) => 1 + (Math.min(v, 3) - 1) * strength);
  m.color.setRGB(ratio[0], ratio[1], ratio[2]);
  _materialCache.set(key, m);
  return m;
}

function prepareSharedMaterials(gltf) {
  const seen = new Set();
  gltf.scene.traverse((o) => {
    if (!o.isMesh || seen.has(o.material)) return;
    const m = o.material;
    seen.add(m);
    if (ALPHA_PARTS.has(m.userData.bagian)) {
      // urutan transparansi rambut tidak stabil saat digabung; potong alfa saja
      m.transparent = false;
      m.alphaTest = 0.45;
      m.depthWrite = true;
    }
    if (m.map) m.map.anisotropy = 4;
  });
}

function colourFor(part, opts) {
  switch (part) {
    case "baju":
      return opts.shirt;
    case "celana":
    case "rok":
      return opts.pants;
    case "hijab":
      return opts.hijab;
    case "celemek":
      return opts.apron;
    default:
      return null;
  }
}

/* ------------------------------------------------------------------ */
/* Retarget: arah segmen figur prosedural -> tulang rig                */
/* ------------------------------------------------------------------ */

// titik ujung tangan dan pergelangan kaki di ruang lokal siku/lutut prosedural (createFigure)
const WRIST = new THREE.Vector3(0, -0.275, 0);
const ANKLE = new THREE.Vector3(0, -0.415, 0);
const ORIGIN = new THREE.Vector3();
const LIMBS = [
  // tulang, tulang ujung (arah istirahat), [sendi, titik lokal] awal dan akhir di figur prosedural
  ["upperarm_l", "lowerarm_l", (f) => [f.armL.shoulder, ORIGIN], (f) => [f.armL.elbow, ORIGIN]],
  ["lowerarm_l", "hand_l", (f) => [f.armL.elbow, ORIGIN], (f) => [f.armL.elbow, WRIST]],
  ["upperarm_r", "lowerarm_r", (f) => [f.armR.shoulder, ORIGIN], (f) => [f.armR.elbow, ORIGIN]],
  ["lowerarm_r", "hand_r", (f) => [f.armR.elbow, ORIGIN], (f) => [f.armR.elbow, WRIST]],
  ["thigh_l", "calf_l", (f) => [f.legL.hip, ORIGIN], (f) => [f.legL.knee, ORIGIN]],
  ["calf_l", "foot_l", (f) => [f.legL.knee, ORIGIN], (f) => [f.legL.knee, ANKLE]],
  ["thigh_r", "calf_r", (f) => [f.legR.hip, ORIGIN], (f) => [f.legR.knee, ORIGIN]],
  ["calf_r", "foot_r", (f) => [f.legR.knee, ORIGIN], (f) => [f.legR.knee, ANKLE]]
];
// tulang yang ikut rotasi tulang lain (telapak tangan dan kaki tetap lurus terhadap lengan/betis)
const FOLLOW = { hand_l: "lowerarm_l", hand_r: "lowerarm_r", foot_l: "calf_l", foot_r: "calf_r" };
const ORDER = [
  "pelvis",
  "spine_01",
  "spine_02",
  "spine_03",
  "neck_01",
  "head",
  "upperarm_l",
  "lowerarm_l",
  "hand_l",
  "upperarm_r",
  "lowerarm_r",
  "hand_r",
  "thigh_l",
  "calf_l",
  "foot_l",
  "thigh_r",
  "calf_r",
  "foot_r"
];

const _v1 = new THREE.Vector3();
const _v2 = new THREE.Vector3();
const _q1 = new THREE.Quaternion();
const _q2 = new THREE.Quaternion();
const IDENTITY = new THREE.Quaternion();

/**
 * Data istirahat sebuah instans .glb, dihitung saat akar instans masih di titik nol tanpa rotasi:
 * rotasi dunia tiap tulang dan arah segmen anggota badan (ruang akar).
 */
function restInfo(rig) {
  rig.updateMatrixWorld(true);
  // GLTFLoader memberi akhiran unik (pelvis_1, spine_01_3) karena delapan rig memakai nama yang sama
  const wanted = new Set([...ORDER, ...LIMBS.map((l) => l[1])]);
  const bones = {};
  rig.traverse((o) => {
    if (!o.isBone) return;
    const base = wanted.has(o.name) ? o.name : o.name.replace(/_\d+$/, "");
    if (wanted.has(base) && !bones[base]) bones[base] = o;
  });
  const restQ = {};
  for (const name of ORDER) {
    const b = bones[name];
    if (b) restQ[name] = b.getWorldQuaternion(new THREE.Quaternion());
  }
  const restDir = {};
  for (const [name, tip] of LIMBS) {
    const a = bones[name].getWorldPosition(new THREE.Vector3());
    const b = bones[tip].getWorldPosition(new THREE.Vector3());
    restDir[name] = b.sub(a).normalize();
  }
  const hipL = bones.thigh_l.getWorldPosition(new THREE.Vector3());
  const hipR = bones.thigh_r.getWorldPosition(new THREE.Vector3());
  return { bones, restQ, restDir, hipMid: hipL.add(hipR).multiplyScalar(0.5) };
}

function jointWorld([obj, local], target) {
  return obj.localToWorld(target.copy(local));
}

/** Atur tulang supaya rotasi dunianya = q (ruang dunia). */
function setWorldQuat(bone, q) {
  bone.parent.getWorldQuaternion(_q2);
  bone.quaternion.copy(_q2.invert().multiply(q));
  bone.updateMatrixWorld(true);
}

/**
 * Arahkan rig mengikuti figur. holder = grup akar instans (posisi/rotasi sama dengan akar figur).
 * Semua delta dinyatakan di ruang akar figur, lalu dikalikan rotasi dunia akarnya.
 */
function retarget(inst, f) {
  const { rest, holder } = inst;
  const { bones, restQ, restDir } = rest;
  f.root.updateMatrixWorld(true);
  holder.updateMatrixWorld(true);
  const rootQ = holder.getWorldQuaternion(new THREE.Quaternion());
  const rootQInv = rootQ.clone().invert();

  // tulang punggung: rotasi lokal spine prosedural dibagi rata ke tiga ruas
  const spineQ = f.spine.quaternion;
  const headQ = f.head.quaternion;
  const delta = {
    pelvis: IDENTITY,
    spine_01: new THREE.Quaternion().slerp(spineQ, 1 / 3),
    spine_02: new THREE.Quaternion().slerp(spineQ, 2 / 3),
    spine_03: spineQ.clone(),
    neck_01: spineQ.clone().multiply(new THREE.Quaternion().slerp(headQ, 0.45)),
    head: spineQ.clone().multiply(headQ)
  };
  for (const [name, , from, to] of LIMBS) {
    jointWorld(from(f), _v1);
    jointWorld(to(f), _v2);
    const dir = _v2.sub(_v1).applyQuaternion(rootQInv).normalize();
    delta[name] = new THREE.Quaternion().setFromUnitVectors(restDir[name], dir);
  }
  for (const [b, src] of Object.entries(FOLLOW)) delta[b] = delta[src];

  for (const name of ORDER) {
    const bone = bones[name];
    if (!bone) continue;
    _q1.copy(rootQ).multiply(delta[name]).multiply(restQ[name]);
    setWorldQuat(bone, _q1);
  }
}

/** Letakkan instans: sendi pinggul rig di titik tengah sendi pinggul figur (duduk), atau kaki di lantai (berdiri). */
function placeHolder(inst, f, standing) {
  const { holder, rest } = inst;
  holder.position.copy(f.root.position);
  holder.quaternion.copy(f.root.quaternion);
  holder.scale.setScalar(inst.scale);
  if (standing) return;
  f.root.updateMatrixWorld(true);
  const target = jointWorld([f.legL.hip, ORIGIN], new THREE.Vector3())
    .add(jointWorld([f.legR.hip, ORIGIN], new THREE.Vector3()))
    .multiplyScalar(0.5);
  if (f.root.parent) f.root.parent.worldToLocal(target);
  const offset = rest.hipMid.clone().multiplyScalar(inst.scale).applyQuaternion(holder.quaternion);
  holder.position.copy(target.sub(offset));
}

/* ------------------------------------------------------------------ */
/* Skinning sekali di CPU untuk figur diam                             */
/* ------------------------------------------------------------------ */

function bakeSkinned(mesh, toSpace) {
  mesh.updateMatrixWorld(true);
  const skel = mesh.skeleton;
  skel.update();
  const geo = mesh.geometry;
  const pos = geo.attributes.position;
  const nor = geo.attributes.normal;
  const si = geo.attributes.skinIndex;
  const sw = geo.attributes.skinWeight;
  // W_i = toSpace * matrixWorld * bindMatrixInverse * boneWorld_i * boneInverse_i * bindMatrix
  const pre = new THREE.Matrix4().multiplyMatrices(toSpace, mesh.matrixWorld).multiply(mesh.bindMatrixInverse);
  const mats = skel.bones.map((b, i) => new THREE.Matrix4().multiplyMatrices(pre, b.matrixWorld).multiply(skel.boneInverses[i]).multiply(mesh.bindMatrix));
  const nmats = mats.map((m) => new THREE.Matrix3().setFromMatrix4(m));
  const n = pos.count;
  const outP = new Float32Array(n * 3);
  const outN = new Float32Array(n * 3);
  const p = new THREE.Vector3();
  const q = new THREE.Vector3();
  const acc = new THREE.Vector3();
  const accN = new THREE.Vector3();
  for (let i = 0; i < n; i++) {
    acc.set(0, 0, 0);
    accN.set(0, 0, 0);
    for (let k = 0; k < 4; k++) {
      const w = sw.getComponent(i, k);
      if (w === 0) continue;
      const bi = si.getComponent(i, k);
      p.fromBufferAttribute(pos, i).applyMatrix4(mats[bi]);
      acc.addScaledVector(p, w);
      if (nor) {
        q.fromBufferAttribute(nor, i).applyMatrix3(nmats[bi]);
        accN.addScaledVector(q, w);
      }
    }
    acc.toArray(outP, i * 3);
    accN.normalize().toArray(outN, i * 3);
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute("position", new THREE.BufferAttribute(outP, 3));
  if (nor) out.setAttribute("normal", new THREE.BufferAttribute(outN, 3));
  if (geo.attributes.uv) out.setAttribute("uv", geo.attributes.uv.clone());
  if (geo.index) out.setIndex(geo.index.clone());
  return out;
}

/* ------------------------------------------------------------------ */
/* Pemasangan                                                          */
/* ------------------------------------------------------------------ */

function buildInstance(gltf, f, index) {
  const name = pickVariant(f.opts, index);
  const src = gltf.scene.getObjectByName(`OR_${name}`);
  if (!src) return null;
  const rig = cloneSkinned(src);
  rig.position.set(0, rig.position.y, 0);
  const holder = new THREE.Group();
  holder.name = `Orang_${name}`;
  holder.add(rig);
  const rest = restInfo(holder);
  const tall = src.userData.tinggi || 1.65;
  const scale = THREE.MathUtils.clamp((f.opts.height || 1.64) / tall, 0.9, 1.12);

  const meshes = [];
  rig.traverse((o) => {
    if (!o.isSkinnedMesh) return;
    const part = o.material.userData.bagian;
    if (part === "sepatu" && f.opts.barefoot) {
      o.visible = false;
      return;
    }
    const hex = colourFor(part, f.opts);
    if (hex != null) o.material = tintedMaterial(o.material, hex);
    else if (part === "badan" && f.opts.skin != null) o.material = tintedMaterial(o.material, f.opts.skin, 0.25);
    o.castShadow = true;
    o.receiveShadow = true;
    meshes.push(o);
  });
  return { holder, rig, rest, scale, meshes, variant: name };
}

/**
 * Ganti figur prosedural di grup people dengan orang dari .glb. Dipanggil sebelum mergeStaticMeshes.
 * Hasil: jumlah figur yang diganti per varian.
 */
export function applyPeopleModel(people, gltf) {
  const figures = people.userData.figures || [];
  const stats = { diganti: 0, berjalan: 0, varian: {} };
  if (!gltf || !figures.length) return stats;
  prepareSharedMaterials(gltf);
  people.updateMatrixWorld(true);
  const toPeople = new THREE.Matrix4().copy(people.matrixWorld).invert();

  figures.forEach((f, index) => {
    const inst = buildInstance(gltf, f, index);
    if (!inst) return;
    const standing = !f.seated;
    f.root.parent.add(inst.holder);
    placeHolder(inst, f, standing);
    retarget(inst, f);

    // lepas mesh badan prosedural (barang yang menempel di sendi tetap)
    for (const m of f.bodyMeshes) {
      m.removeFromParent();
      m.geometry.dispose();
    }
    stats.varian[inst.variant] = (stats.varian[inst.variant] || 0) + 1;
    stats.diganti++;

    if (f.walker) {
      markDynamic(inst.holder);
      for (const m of inst.meshes) {
        m.castShadow = false;
        m.frustumCulled = false;
      }
      registerAnimator(() => {
        placeHolder(inst, f, true);
        retarget(inst, f);
      });
      stats.berjalan++;
      return;
    }

    // figur diam: skinning dihitung sekali, lalu jadi mesh biasa yang bisa digabung
    inst.holder.updateMatrixWorld(true);
    for (const m of inst.meshes) {
      if (!m.visible) continue;
      const baked = new THREE.Mesh(bakeSkinned(m, toPeople), m.material);
      baked.name = m.name;
      baked.castShadow = true;
      baked.receiveShadow = true;
      people.add(baked);
    }
    inst.holder.removeFromParent();
  });
  console.info("[orang] figur diganti model .glb:", stats);
  return stats;
}
