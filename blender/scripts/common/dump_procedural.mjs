/**
 * Ekspor geometri prosedural Three.js ke berkas perantara untuk Blender.
 *
 * Builder asli (building, furniture, stalls, props, details, stallClutter) dijalankan
 * apa adanya di Node. Kanvas tekstur disediakan oleh @napi-rs/canvas, font Arial diambil
 * dari folder font Windows. Hasilnya:
 *
 *   <out>/manifest.json   daftar mesh, material, tekstur, dan node dinamis
 *   <out>/buffer.bin      posisi, normal, UV, dan indeks semua mesh (little endian)
 *   <out>/tex/*.jpg|png   kanvas tekstur persis seperti yang dibuat materials.js dkk.
 *
 * Posisi ditulis dalam koordinat dunia Three (Y atas). Mesh di bawah node dinamis
 * (kipas, panel plafon yang lepas) ditulis relatif terhadap node dinamis terdekat.
 *
 * Setiap mesh diberi label paket dengan zoneOf() dari src/scene/zones.js (dipakai juga
 * oleh aplikasi untuk menyembunyikan mesh yang digantikan .glb): WA (paket 1), WB (paket 2),
 * KD (paket 3), MP (paket 4) atau KEEP (tetap prosedural).
 *
 * Pemakaian (dari root repo, setelah `npm install` di folder ini):
 *   node blender/scripts/common/dump_procedural.mjs <folder_keluaran> [WA,WB,KD]
 */
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = process.env.GRAFKOM_REPO || path.resolve(HERE, "..", "..", "..");
const APP = path.join(REPO, "praktikum-threejs-06");
const SCENE = path.join(APP, "src", "scene");

// ---------------------------------------------------------------------------
// Kanvas untuk Node
// ---------------------------------------------------------------------------
const req = createRequire(path.join(HERE, "package.json"));
const { createCanvas, GlobalFonts } = req("@napi-rs/canvas");
const FONTS = path.join(process.env.WINDIR || "C:\\Windows", "Fonts");
for (const [file, fam] of [
  ["arial.ttf", "Arial"],
  ["arialbd.ttf", "Arial"],
  ["consola.ttf", "monospace"],
  ["consolab.ttf", "monospace"]
]) {
  const p = path.join(FONTS, file);
  if (fs.existsSync(p)) GlobalFonts.registerFromPath(p, fam);
}
// Nama kanvas diambil dari kode pembuatnya (variabel `const x = make(...)` atau nama
// fungsi seperti createExSoeBannerTexture) supaya material tekstur punya nama yang jelas.
const SKIP_FN = new Set(["makeCanvas", "paintPixels", "createCanvasTexture", "createSignTexture", "toTexture", "make"]);
const ENTRY_FN = new Set(["createDetails", "createStalls", "createStallClutter", "createProps", "createMaterials", "textures"]);
const GENERIC = new Set(["canvas", "c", "map", "bump", "tex", "ctx"]);
const srcCache = new Map();
function sourceLine(file, line) {
  if (!srcCache.has(file)) srcCache.set(file, fs.readFileSync(file, "utf8").split(/\r?\n/));
  return srcCache.get(file)[line - 1] || "";
}
function canvasName() {
  const frames = new Error().stack.split("\n").slice(2);
  for (const fr of frames) {
    const m = fr.match(/at (?:([\w.<>]+) \()?(file:\/\/\/[^)]+):(\d+):\d+\)?$/);
    if (!m) continue;
    const file = fileURLToPath(m[2]);
    if (!file.startsWith(SCENE) || file.endsWith("noise.js")) continue;
    const fn = (m[1] || "").split(".").pop();
    if (SKIP_FN.has(fn)) continue;
    const ln = Number(m[3]);
    const here = sourceLine(file, ln).match(/(?:const|let)\s+(\w+)\s*=/);
    if (here && !GENERIC.has(here[1])) return here[1];
    if (fn && fn !== "<anonymous>" && !ENTRY_FN.has(fn)) return fn.replace(/^(create|build)/, "").replace(/(Texture|Maps)$/, "");
    for (let k = 1; k < 4; k++) {
      const line = sourceLine(file, ln - k);
      const c = line.match(/(?:const|let)\s+(\w+)\s*=/) || line.match(/^\s*(\w+):\s*\w+\(/);
      if (c) return c[1];
    }
    return path.basename(file, ".js");
  }
  return null;
}
globalThis.document = {
  createElement(tag) {
    if (tag !== "canvas") throw new Error("hanya <canvas> yang didukung: " + tag);
    const c = createCanvas(1, 1);
    c.__name = canvasName();
    return c;
  }
};

// Instans three yang sama dengan yang di-import modul scene (build ESM)
const THREE = await import(pathToFileURL(path.join(APP, "node_modules", "three", "build", "three.module.js")).href);
const imp = (f) => import(pathToFileURL(path.join(SCENE, f)).href);
const { LAYOUT_SPEC } = await imp("layoutSpec.js");
const { createMaterials } = await imp("materials.js");
const { createBuilding } = await imp("building.js");
const { createFurniture } = await imp("furniture.js");
const { createStalls } = await imp("stalls.js");
const { createProps } = await imp("props.js");
const { createDetails } = await imp("details.js");
const { createStallClutter } = await imp("stallClutter.js");

// ---------------------------------------------------------------------------
// Aturan paket: satu sumber dengan aplikasi (src/scene/zones.js)
// ---------------------------------------------------------------------------
const { zoneOf, pathOf, tagProcedural } = await imp("zones.js");

// ---------------------------------------------------------------------------
// Nama material lokal: dibaca dari kode sumber (kunci objek M di details.js dkk.)
// ---------------------------------------------------------------------------
const hints = new Map();
for (const f of ["details.js", "stallClutter.js", "stalls.js", "furniture.js", "props.js"]) {
  const src = fs.readFileSync(path.join(SCENE, f), "utf8");
  for (const m of src.matchAll(/(\w+):\s*flatMat\(0x([0-9a-fA-F]{6})/g)) {
    const hex = "#" + m[2].toLowerCase();
    if (!hints.has(hex)) hints.set(hex, m[1]);
  }
  for (const m of src.matchAll(/(\w+):\s*(?:glow\()?new THREE\.MeshStandardMaterial\(\{\s*color:\s*0x([0-9a-fA-F]{6})/g)) {
    const hex = "#" + m[2].toLowerCase();
    if (!hints.has(hex)) hints.set(hex, m[1]);
  }
  for (const m of src.matchAll(/(?:const|let)\s+(\w+)\s*=\s*new THREE\.MeshStandardMaterial\(\{\s*color:\s*0x([0-9a-fA-F]{6})/g)) {
    const hex = "#" + m[2].toLowerCase();
    if (!hints.has(hex)) hints.set(hex, m[1].replace(/Mat$/, ""));
  }
}

// ---------------------------------------------------------------------------
// Bangun scene prosedural
// ---------------------------------------------------------------------------
const materials = createMaterials();
materials.registerNightGlow = (m) => m;

const roots = [
  createBuilding(LAYOUT_SPEC, materials),
  createFurniture(LAYOUT_SPEC, materials),
  createStalls(LAYOUT_SPEC, materials),
  createProps(LAYOUT_SPEC, materials),
  createDetails(LAYOUT_SPEC, materials),
  createStallClutter(LAYOUT_SPEC, materials)
];

// Nama kipas/APAR, kepala dan rotor kipas, dinding utara Wing A, panel plafon lepas
tagProcedural({ building: roots[0], props: roots[3], details: roots[4] }, LAYOUT_SPEC);

const scene = new THREE.Scene();
roots.forEach((r) => scene.add(r));
scene.updateMatrixWorld(true);

// ---------------------------------------------------------------------------
// Keluaran
// ---------------------------------------------------------------------------
const OUT = path.resolve(process.argv[2] || path.join(HERE, "_dump"));
const WANT = new Set((process.argv[3] || "WA,WB,KD").split(","));
fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(path.join(OUT, "tex"), { recursive: true });

const matIndex = new Map();
const matList = [];
const texIndex = new Map();
const texList = [];
const matNames = new Map();
for (const [k, v] of Object.entries(materials)) if (v && v.isMaterial) matNames.set(v, k);

function hasAlpha(canvas) {
  const d = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
  for (let i = 3; i < d.length; i += 4) if (d[i] < 250) return true;
  return false;
}

function texId(tex) {
  if (!tex || !tex.image) return null;
  if (texIndex.has(tex.image)) return texIndex.get(tex.image);
  const id = texList.length;
  const img = tex.image;
  const srgb = tex.colorSpace === THREE.SRGBColorSpace;
  const alpha = hasAlpha(img);
  const fmt = srgb && !alpha ? "jpg" : "png";
  const file = `t${String(id).padStart(3, "0")}.${fmt}`;
  fs.writeFileSync(path.join(OUT, "tex", file), fmt === "jpg" ? img.toBuffer("image/jpeg", 93) : img.toBuffer("image/png"));
  texList.push({ id, file, name: img.__name || null, w: img.width, h: img.height, srgb, alpha });
  texIndex.set(img, id);
  return id;
}

function uvMatrix(tex) {
  if (!tex) return null;
  tex.updateMatrix();
  return tex.matrix.elements.slice(); // Matrix3 kolom-mayor
}

function matId(m) {
  if (matIndex.has(m)) return matIndex.get(m);
  const id = matList.length;
  const hex = (c) => (c ? "#" + c.getHexString() : null);
  const color = hex(m.color);
  matList.push({
    id,
    name: matNames.get(m) || null,
    hint: m.map ? null : hints.get(color) || null,
    color,
    emissive: hex(m.emissive),
    emissiveIntensity: m.emissiveIntensity ?? 0,
    roughness: m.roughness ?? 1,
    metalness: m.metalness ?? 0,
    opacity: m.opacity,
    transparent: !!m.transparent,
    alphaTest: m.alphaTest || 0,
    doubleSided: m.side === THREE.DoubleSide,
    bumpScale: m.bumpMap ? m.bumpScale : 0,
    envMapIntensity: m.envMapIntensity ?? 1,
    decal: !!m.polygonOffset,
    metricUV: !!m.userData?.metricUV,
    map: texId(m.map),
    mapUV: uvMatrix(m.map),
    roughnessMap: texId(m.roughnessMap),
    roughnessUV: uvMatrix(m.roughnessMap),
    bumpMap: texId(m.bumpMap),
    bumpUV: uvMatrix(m.bumpMap),
    emissiveMap: texId(m.emissiveMap)
  });
  matIndex.set(m, id);
  return id;
}

const chunks = [];
let byteLen = 0;
function push(arr) {
  const off = byteLen;
  const b = Buffer.from(arr.buffer, arr.byteOffset, arr.byteLength);
  chunks.push(b);
  byteLen += b.length;
  return off;
}

const dynNodes = [];
const dynIndex = new Map();
const nearestDyn = (o) => {
  for (let p = o.parent; p; p = p.parent) if (p.userData?.dynamic) return p;
  return null;
};
const selfOrDyn = (o) => (o.userData?.dynamic ? o : nearestDyn(o));

/**
 * Node dinamis disimpan dengan "anchor" (matriks dunia induk statisnya) dan matriks lokal
 * relatif terhadap anchor atau node dinamis induknya, sehingga rotasi lokalnya sama persis
 * dengan objek Three asli dan bisa dianimasikan dengan rumus yang sama.
 */
function registerDyn(node, zone) {
  if (dynIndex.has(node)) return dynIndex.get(node);
  const parentDyn = nearestDyn(node);
  const parentId = parentDyn ? registerDyn(parentDyn, zone) : null;
  const id = dynNodes.length;
  dynIndex.set(node, id);
  const anchor = parentDyn ? null : node.parent.matrixWorld.elements.slice();
  dynNodes.push({
    id,
    zone,
    name: node.name || `dyn_${id}`,
    parent: parentId,
    anchor,
    position: node.position.toArray(),
    quaternion: node.quaternion.toArray(),
    rotation: [node.rotation.x, node.rotation.y, node.rotation.z],
    scale: node.scale.toArray(),
    path: pathOf(node)
  });
  return id;
}

const meshes = [];
const box3 = new THREE.Box3();
const center = new THREE.Vector3();
const v = new THREE.Vector3();

scene.traverse((o) => {
  if (!o.isMesh) return;
  if (o.isInstancedMesh) throw new Error("InstancedMesh belum didukung");
  const names = pathOf(o);
  const geo = o.geometry;
  box3.setFromBufferAttribute(geo.attributes.position).applyMatrix4(o.matrixWorld);
  box3.getCenter(center);
  // Bendera "northWallA" bisa ada di mesh itu sendiri
  const zone = zoneOf(names, [center.x, center.y, center.z], o.userData);
  if (!WANT.has(zone)) return;

  const dyn = selfOrDyn(o);
  let frame = o.matrixWorld;
  let dynId = null;
  if (dyn) {
    dynId = registerDyn(dyn, zone);
    frame = new THREE.Matrix4().copy(dyn.matrixWorld).invert().multiply(o.matrixWorld);
  }

  const pos = geo.attributes.position;
  const P = new Float32Array(pos.count * 3);
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(frame);
    P.set([v.x, v.y, v.z], i * 3);
  }
  let N = null;
  if (geo.attributes.normal) {
    const nm = new THREE.Matrix3().getNormalMatrix(frame);
    const n = geo.attributes.normal;
    N = new Float32Array(n.count * 3);
    for (let i = 0; i < n.count; i++) {
      v.fromBufferAttribute(n, i).applyMatrix3(nm).normalize();
      N.set([v.x, v.y, v.z], i * 3);
    }
  }
  const UV = geo.attributes.uv ? new Float32Array(geo.attributes.uv.array) : null;
  const I = geo.index ? new Uint32Array(geo.index.array) : Uint32Array.from({ length: pos.count }, (_, i) => i);
  const mats = Array.isArray(o.material) ? o.material : [o.material];
  const groups =
    Array.isArray(o.material) && geo.groups.length
      ? geo.groups.map((g) => ({ start: g.start, count: g.count, mat: matId(mats[g.materialIndex ?? 0]) }))
      : [{ start: 0, count: I.length, mat: matId(mats[0]) }];

  meshes.push({
    zone,
    path: names,
    name: o.name || null,
    dyn: dynId,
    flip: frame.determinant() < 0,
    castShadow: o.castShadow,
    receiveShadow: o.receiveShadow,
    center: [center.x, center.y, center.z],
    count: pos.count,
    pos: push(P),
    nrm: N ? push(N) : null,
    uv: UV ? push(UV) : null,
    idx: push(I),
    idxCount: I.length,
    groups
  });
});

fs.writeFileSync(path.join(OUT, "buffer.bin"), Buffer.concat(chunks));
fs.writeFileSync(
  path.join(OUT, "manifest.json"),
  JSON.stringify({ spec: LAYOUT_SPEC, materials: matList, textures: texList, meshes, dynamic: dynNodes })
);
const tally = {};
for (const m of meshes) {
  tally[m.zone] ??= { mesh: 0, tri: 0 };
  tally[m.zone].mesh++;
  tally[m.zone].tri += m.idxCount / 3;
}
console.log("[dump]", JSON.stringify(tally), `${matList.length} material, ${texList.length} tekstur, ${dynNodes.length} node dinamis`);
