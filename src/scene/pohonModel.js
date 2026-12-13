import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { applyWind } from "./wind.js";
import { markDynamic } from "./animation.js";
import { site } from "./site/layout.js";
import { plantHeight } from "./site/plants.js";

const FILE = "pohon.glb";
const LOD_DIST = 28;

export function loadTreeModel() {
  const q = new URLSearchParams(window.location.search);
  if (q.get("pohon") === "prosedural" || q.get("model") === "prosedural") return Promise.resolve(null);
  return new GLTFLoader().loadAsync(`${import.meta.env.BASE_URL}models/${FILE}`).catch((err) => {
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

// The export supplies two LODs. Keep its node offsets, textures and scale intact.
// Group the more distant trees by site sector so off-screen groves can be culled.
export function createTrees(gltf) {
  const group = new THREE.Group();
  group.name = "Pohon peneduh";
  const near = gltf.scene.getObjectByName("PH_pohon");
  const far = gltf.scene.getObjectByName("PH_pohon_jauh");
  prepare(gltf.scene);
  const sectors = new Map();
  site.trees.concat(site.ornamentals).forEach(([x, z, h], i) => {
    const tree = new THREE.Object3D();
    tree.position.set(x, plantHeight(x, z), z);
    tree.rotation.y = i * 2.399963;
    if (i < 11) {
      const lod = new THREE.LOD();
      lod.name = "Pohon " + (i + 1);
      lod.addLevel(near.clone(), 0);
      lod.addLevel(far.clone(), LOD_DIST, 0.12);
      lod.position.copy(tree.position);
      lod.rotation.copy(tree.rotation);
      lod.scale.setScalar(h / near.userData.tinggi);
      group.add(markDynamic(lod));
    } else {
      const key = Math.floor((x + 25) / 65) + "," + Math.floor((z + 5) / 55);
      if (!sectors.has(key)) sectors.set(key, []);
      tree.scale.setScalar(h / (far.userData.tinggi || 4.64));
      tree.updateMatrix();
      sectors.get(key).push(tree.matrix);
    }
  });
  // The wood node contains two primitives. Include both descendants and
  // their parent transform when creating the batches.
  far.updateMatrixWorld(true);
  for (const [sector, trees] of sectors) {
    far.traverse((part) => {
      if (!part.isMesh) return;
      const mesh = new THREE.InstancedMesh(part.geometry, part.material, trees.length);
      mesh.name = part.name + " " + sector;
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      trees.forEach((matrix, i) => mesh.setMatrixAt(i, matrix.clone().multiply(part.matrixWorld)));
      group.add(mesh);
    });
  }
  return group;
}
