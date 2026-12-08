/**
 * Bandingkan .glb paket dengan geometri prosedural aslinya (hasil dump_procedural.mjs).
 *
 *   node blender/scripts/common/verify_glb.mjs <file.glb> <folder_dump> <ZONA>
 *
 * Laporan:
 *  - cakupan: persen verteks segitiga prosedural zona itu yang ada di .glb (toleransi 1 mm)
 *  - tambahan: verteks .glb yang tidak berasal dari prosedural (detail baru dari Blender)
 *  - bounding box seluruh .glb dibanding bounding box prosedural
 *  - node bernama (dinamis) beserta posisi dunianya
 */
import fs from "node:fs";
import path from "node:path";

const [glbPath, dumpDir, zone] = process.argv.slice(2);
const TOL = 1e-3;

function readGlb(file) {
  const b = fs.readFileSync(file);
  const jsonLen = b.readUInt32LE(12);
  const json = JSON.parse(b.subarray(20, 20 + jsonLen).toString("utf8"));
  const binStart = 20 + jsonLen + 8;
  const bin = b.subarray(binStart);
  return { json, bin };
}

function accessor(g, i) {
  const a = g.json.accessors[i];
  const bv = g.json.bufferViews[a.bufferView];
  const comps = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type];
  const off = (bv.byteOffset || 0) + (a.byteOffset || 0);
  const T = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array, 5121: Uint8Array }[a.componentType];
  const stride = bv.byteStride ? bv.byteStride / T.BYTES_PER_ELEMENT : comps;
  const raw = new T(g.bin.buffer, g.bin.byteOffset + off, (a.count - 1) * stride + comps);
  const out = new Float64Array(a.count * comps);
  for (let k = 0; k < a.count; k++) for (let c = 0; c < comps; c++) out[k * comps + c] = raw[k * stride + c];
  return out;
}

function mul(a, b) {
  const o = new Array(16).fill(0);
  for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k];
  return o;
}

function local(n) {
  if (n.matrix) return n.matrix;
  const [x, y, z, w] = n.rotation || [0, 0, 0, 1];
  const [sx, sy, sz] = n.scale || [1, 1, 1];
  const [tx, ty, tz] = n.translation || [0, 0, 0];
  return [
    (1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
    2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
    2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0,
    tx, ty, tz, 1
  ];
}

const g = readGlb(glbPath);
const key = (x, y, z) => `${Math.round(x / TOL)},${Math.round(y / TOL)},${Math.round(z / TOL)}`;
const glbSet = new Set();
let glbVerts = 0;
let glbTris = 0;
const bb = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
const named = [];
const visit = (ni, parent) => {
  const n = g.json.nodes[ni];
  const m = mul(parent, local(n));
  if (n.mesh !== undefined) {
    for (const p of g.json.meshes[n.mesh].primitives) {
      const pos = accessor(g, p.attributes.POSITION);
      for (let i = 0; i < pos.length; i += 3) {
        const x = m[0] * pos[i] + m[4] * pos[i + 1] + m[8] * pos[i + 2] + m[12];
        const y = m[1] * pos[i] + m[5] * pos[i + 1] + m[9] * pos[i + 2] + m[13];
        const z = m[2] * pos[i] + m[6] * pos[i + 1] + m[10] * pos[i + 2] + m[14];
        glbSet.add(key(x, y, z));
        glbVerts++;
        bb[0] = Math.min(bb[0], x); bb[1] = Math.min(bb[1], y); bb[2] = Math.min(bb[2], z);
        bb[3] = Math.max(bb[3], x); bb[4] = Math.max(bb[4], y); bb[5] = Math.max(bb[5], z);
      }
      glbTris += (p.indices !== undefined ? g.json.accessors[p.indices].count : pos.length / 3) / 3;
    }
  }
  if (n.extras && n.extras.dynamic) named.push([n.name, m[12].toFixed(3), m[13].toFixed(3), m[14].toFixed(3)]);
  for (const c of n.children || []) visit(c, m);
};
const I = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
for (const ni of g.json.scenes[0].nodes) visit(ni, I);

// prosedural
const man = JSON.parse(fs.readFileSync(path.join(dumpDir, "manifest.json"), "utf8"));
const buf = fs.readFileSync(path.join(dumpDir, "buffer.bin"));
const dyn = man.dynamic;
const dynWorld = (id) => {
  const d = dyn[id];
  const q = d.quaternion;
  const L = local({ translation: d.position, rotation: q, scale: d.scale });
  return d.parent === null ? mul(d.anchor, L) : mul(dynWorld(d.parent), L);
};
let total = 0;
let hit = 0;
const pbb = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
const procSet = new Set();
const misses = {};
for (const me of man.meshes) {
  if (me.zone !== zone) continue;
  const P = new Float32Array(buf.buffer, buf.byteOffset + me.pos, me.count * 3);
  const M = me.dyn === null ? I : dynWorld(me.dyn);
  for (let i = 0; i < me.count; i++) {
    const a = P[i * 3], b = P[i * 3 + 1], c = P[i * 3 + 2];
    const x = M[0] * a + M[4] * b + M[8] * c + M[12];
    const y = M[1] * a + M[5] * b + M[9] * c + M[13];
    const z = M[2] * a + M[6] * b + M[10] * c + M[14];
    const k = key(x, y, z);
    procSet.add(k);
    total++;
    if (glbSet.has(k)) hit++;
    else misses[me.path.join("/")] = (misses[me.path.join("/")] || 0) + 1;
    pbb[0] = Math.min(pbb[0], x); pbb[1] = Math.min(pbb[1], y); pbb[2] = Math.min(pbb[2], z);
    pbb[3] = Math.max(pbb[3], x); pbb[4] = Math.max(pbb[4], y); pbb[5] = Math.max(pbb[5], z);
  }
}
let extra = 0;
for (const k of glbSet) if (!procSet.has(k)) extra++;
const f = (a) => a.map((v) => v.toFixed(3)).join(", ");
console.log(`GLB ${path.basename(glbPath)}: ${g.json.meshes.length} mesh, ${glbTris} segitiga, ${g.json.materials.length} material, ${(g.json.images || []).length} gambar`);
console.log(`cakupan verteks prosedural ${zone}: ${hit}/${total} (${((hit / total) * 100).toFixed(2)}%)`);
console.log(`verteks unik .glb di luar prosedural (detail Blender): ${extra} dari ${glbSet.size}`);
console.log(`bbox glb  : [${f(bb)}]`);
console.log(`bbox spec : [${f(pbb)}]`);
if (named.length) console.log("node dinamis:", named.map((n) => n.join(" ")).join(" | "));
const top = Object.entries(misses).sort((a, b) => b[1] - a[1]).slice(0, 10);
if (top.length) console.log("verteks prosedural yang tidak ditemukan (teratas):", top);
