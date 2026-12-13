import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

import { applyWind } from "./wind.js";
import { markDynamic } from "./animation.js";

/**
 * Pohon peneduh dari Blender (public/models/pohon.glb, paket PH_, model CC0 Poly Haven tree_small_02
 * yang dirampingkan menjadi kartu daun). outdoor.js tetap membuat pohon prosedural; setiap pohon
 * kanopi (userData.canopyTree) diganti salinan .glb setinggi pohon aslinya dengan putaran acak,
 * sebagai THREE.LOD: PH_pohon (sekitar 20 ribu segitiga) dekat kamera, PH_pohon_jauh (5 ribu) di
 * atas LOD_DIST meter. Karena itu pohon tidak ikut digabung mergeStaticMeshes.
 * Daun tetap bergoyang dengan shader angin yang sama (wind.js).
 *
 * URL:  ?pohon=prosedural  -> pohon tetap prosedural
 */

const FILE = "pohon.glb";
const LOD_DIST = 28;

export function loadTreeModel() {
  const q = new URLSearchParams(window.location.search);
  if (q.get("pohon") === "prosedural" || q.get("model") === "prosedural") return Promise.resolve(null);
  return new GLTFLoader()
    .loadAsync(`${import.meta.env.BASE_URL}models/${FILE}`)
    .catch((err) => {
      console.warn(`[pohon] ${FILE} gagal dimuat, pohon tetap prosedural:`, err);
      return null;
    });
}

function prepare(src) {
  src.traverse((o) => {
    if (!o.isMesh) return;
    const m = o.material;
    o.castShadow = true;
    o.receiveShadow = true;
    if (m.userData.bagian === "daun") {
      // kartu daun: potong alfa (tanpa pengurutan transparan), dua sisi, ikut angin
      m.transparent = false;
      m.alphaTest = 0.5;
      m.side = THREE.DoubleSide;
      m.depthWrite = true;
      m.userData.unique = true;
      applyWind(m, { strength: 0.07, minY: 1.4, maxY: 6.5 });
    }
    for (const key of ["map", "normalMap"]) if (m[key]) m[key].anisotropy = 4;
  });
}

export function applyTreeModel(outdoorGroup, gltf) {
  const stats = { diganti: 0 };
  if (!gltf) return stats;
  const near = gltf.scene.getObjectByName("PH_pohon");
  const far = gltf.scene.getObjectByName("PH_pohon_jauh");
  if (!near) return stats;
  prepare(gltf.scene);
  const tall = near.userData.tinggi || 4.6;

  const trees = [];
  outdoorGroup.traverse((o) => {
    if (o.userData.canopyTree) trees.push(o);
  });
  outdoorGroup.updateMatrixWorld(true);
  const box = new THREE.Box3();
  for (const tree of trees) {
    box.setFromObject(tree);
    const height = box.max.y - tree.getWorldPosition(new THREE.Vector3()).y;
    const copy = new THREE.LOD();
    copy.addLevel(near.clone(), 0);
    if (far) copy.addLevel(far.clone(), LOD_DIST);
    copy.name = "PohonPeneduh";
    markDynamic(copy);
    copy.position.copy(tree.position);
    copy.rotation.y = tree.userData.canopyTree.seed * 2.399963; // sudut emas: putaran berbeda tiap pohon
    copy.scale.setScalar(height / tall);
    tree.parent.add(copy);
    tree.removeFromParent();
    stats.diganti++;
  }
  console.info("[pohon] pohon kanopi diganti model .glb:", stats);
  return stats;
}
