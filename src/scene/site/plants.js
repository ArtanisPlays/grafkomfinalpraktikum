import * as THREE from "three";
import { applyWind, foliageBlob } from "../wind.js";
import { createRng } from "../noise.js";
import { flatMat, cyl } from "../geomUtils.js";
import { site } from "./layout.js";
import { containsXZ, exteriorHeight } from "./terrain.js";
function createCanopyTree(scale, seed, materials, outdoorMats) {
  const tree = new THREE.Group();
  const rng = createRng(seed);

  // Main trunk + slight natural lean
  const trunkH = (2.2 + rng() * 0.6) * scale;
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.16 * scale, 0.28 * scale, trunkH, 9), materials.bark);
  trunk.position.y = trunkH / 2;
  trunk.rotation.z = (rng() - 0.5) * 0.08;
  trunk.castShadow = true;
  trunk.receiveShadow = true;
  tree.add(trunk);

  // 3 spreading branches
  const branchCount = 3;
  const foliageMats = [outdoorMats.canopyDark, outdoorMats.canopyBright, outdoorMats.canopyMid];

  for (let i = 0; i < branchCount; i++) {
    const angle = (i / branchCount) * Math.PI * 2 + rng() * 0.6;
    const tilt = 0.42 + rng() * 0.25;
    const bLen = (1.3 + rng() * 0.5) * scale;

    const branchPivot = new THREE.Group();
    branchPivot.position.y = trunkH * (0.72 + rng() * 0.18);
    branchPivot.rotation.y = angle;

    const branch = new THREE.Mesh(new THREE.CylinderGeometry(0.06 * scale, 0.13 * scale, bLen, 7), materials.bark);
    branch.position.set(Math.sin(tilt) * bLen * 0.5, Math.cos(tilt) * bLen * 0.5, 0);
    branch.rotation.z = -tilt;
    branch.castShadow = true;
    branchPivot.add(branch);

    // Foliage puffs at branch tip
    const tipX = Math.sin(tilt) * bLen * 0.9;
    const tipY = Math.cos(tilt) * bLen * 0.9;
    for (let c = 0; c < 5; c++) {
      const r = (c < 3 ? 0.85 + rng() * 0.55 : 0.5 + rng() * 0.3) * scale;
      const puff = new THREE.Mesh(foliageBlob(i * 3 + c), foliageMats[(i + c) % foliageMats.length]);
      puff.scale.set(r * (1.0 + rng() * 0.25), r * (0.78 + rng() * 0.18), r * (1.0 + rng() * 0.25));
      puff.position.set(
        tipX + (rng() - 0.5) * (c < 3 ? 0.9 : 1.9) * scale,
        tipY + (rng() - 0.3) * (c < 3 ? 0.65 : 1.0) * scale,
        (rng() - 0.5) * (c < 3 ? 0.9 : 1.9) * scale,
      );
      puff.rotation.set(rng() * 0.4, rng() * Math.PI, rng() * 0.4);
      puff.castShadow = true;
      puff.receiveShadow = true;
      branchPivot.add(puff);
    }

    tree.add(branchPivot);
  }

  // Central crown cap
  const topCrown = new THREE.Mesh(foliageBlob(1), outdoorMats.canopyBright);
  topCrown.scale.set(1.35 * scale, 1.05 * scale, 1.3 * scale);
  topCrown.position.y = trunkH + 1.05 * scale;
  topCrown.castShadow = true;
  topCrown.receiveShadow = true;
  tree.add(topCrown);

  return tree;
}
function createBambooPalmCluster(scale, seed, materials, outdoorMats) {
  const palm = new THREE.Group();
  const rng = createRng(seed);
  const stemCount = 6;
  // Creased, tapering blades curve away from the crown.
  const bladeGeo = new THREE.PlaneGeometry(1, 1, 2, 8);
  const pos = bladeGeo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const t = pos.getY(i) + 0.5;
    const side = pos.getX(i) * 2;
    pos.setXYZ(i, side * 0.065 * Math.sin(Math.PI * t), 1.4 * t - 1.2 * t * t, 0.94 * t + Math.abs(side) * 0.018);
  }
  bladeGeo.computeVertexNormals();

  for (let i = 0; i < stemCount; i++) {
    const angle = (i / stemCount) * Math.PI * 2 + rng() * 0.4;
    const splay = 0.16 + rng() * 0.18;
    const stemH = (1.35 + rng() * 0.7) * scale;

    const stemPivot = new THREE.Group();
    stemPivot.rotation.y = angle;

    const stem = new THREE.Mesh(
      new THREE.CylinderGeometry(0.022 * scale, 0.035 * scale, stemH, 6),
      outdoorMats.palmStem,
    );
    stem.position.set(Math.sin(splay) * stemH * 0.5, Math.cos(splay) * stemH * 0.5, 0);
    stem.rotation.z = -splay;
    stem.castShadow = true;
    stemPivot.add(stem);

    // Radiating spiky frond blades at top of stem
    const topX = Math.sin(splay) * stemH;
    const topY = Math.cos(splay) * stemH;
    const frondCluster = new THREE.Group();
    frondCluster.position.set(topX, topY, 0);

    for (let b = 0; b < 18; b++) {
      const bAngle = (b / 18) * Math.PI * 2 + rng() * 0.3;
      const bPitch = -0.68 + rng() * 1.2;
      const blade = new THREE.Mesh(bladeGeo, b % 2 === 0 ? outdoorMats.palmFrond : materials.foliageBright);
      blade.scale.multiplyScalar(scale * (0.75 + rng() * 0.35));
      blade.rotation.order = "YXZ";
      blade.rotation.y = bAngle;
      blade.rotation.x = bPitch;
      blade.castShadow = true;
      frondCluster.add(blade);
    }

    stemPivot.add(frondCluster);
    palm.add(stemPivot);
  }

  return palm;
}

export function createPlants(useFallback) {
  const plants = new THREE.Group();
  plants.name = "Taman";
  const bark = flatMat(0x685039);
  const frond = applyWind(new THREE.MeshStandardMaterial({ color: 0x628541, side: THREE.DoubleSide }), {
    strength: 0.04,
    minY: 0.1,
    maxY: 2.8,
  });
  const foliage = (color) =>
    applyWind(new THREE.MeshStandardMaterial({ color, vertexColors: true }), {
      strength: 0.035,
      minY: 0.4,
      maxY: 3,
      leaf: 6,
    });
  const leaves = { canopyDark: foliage(0x426526), canopyMid: foliage(0x749231), canopyBright: foliage(0x99ab46) };
  for (const [i, [x, z, h]] of site.palms.entries()) {
    const palm = createBambooPalmCluster(
      h,
      i + 319,
      {
        foliageBright: applyWind(new THREE.MeshStandardMaterial({ color: 0x8fa540, side: THREE.DoubleSide }), {
          strength: 0.04,
        }),
      },
      { palmFrond: frond, palmStem: flatMat(0x83734c) },
    );
    palm.name = "Palem";
    palm.position.set(x, plantHeight(x, z), z);
    plants.add(palm);
  }
  // Short tufts break up the silhouettes of the grass islands at eye level.
  const blade = new THREE.BufferGeometry();
  blade.setAttribute("position", new THREE.Float32BufferAttribute([-0.012, 0, 0, 0.012, 0, 0, 0.035, 0.095, 0.014], 3));
  blade.computeVertexNormals();
  const grass = new THREE.InstancedMesh(
    blade,
    applyWind(new THREE.MeshStandardMaterial({ side: THREE.DoubleSide }), {
      strength: 0.008,
      minY: -0.16,
      maxY: -0.06,
    }),
    11000,
  );
  grass.name = "Rumput";
  grass.receiveShadow = true;
  grass.userData.noAO = true;
  const random = createRng(482);
  const tuft = new THREE.Object3D();
  const tint = new THREE.Color();
  let count = 0;
  for (const bed of site.beds) {
    const bounds = new THREE.Box2().setFromPoints(bed.map((p) => new THREE.Vector2(...p)));
    for (let i = 0; i < 2700; i++) {
      const x = bounds.min.x + random() * (bounds.max.x - bounds.min.x);
      const z = bounds.min.y + random() * (bounds.max.y - bounds.min.y);
      if (!containsXZ(bed, x, z)) continue;
      tuft.position.set(x, site.grade + 0.089, z);
      tuft.rotation.y = random() * Math.PI * 2;
      tuft.scale.setScalar(0.34 + random() * 0.85);
      tuft.updateMatrix();
      grass.setMatrixAt(count, tuft.matrix);
      grass.setColorAt(count++, tint.setHSL(0.19 + random() * 0.07, 0.36 + random() * 0.3, 0.22 + random() * 0.24));
    }
  }
  grass.count = count;
  plants.add(grass);
  const mixed = useFallback ? site.ornamentals.concat(site.trees) : [];
  mixed.forEach(([x, z, h], i) => {
    const plant = createCanopyTree(h / 5.4, 531 + i, { bark }, leaves);
    plant.position.set(x, plantHeight(x, z), z);
    plant.name = "Pohon taman";
    plants.add(plant);
  });

  // Soil, grass and leaf litter occur in patches under the actual canopies.
  const rng = createRng(130);
  const litter = new THREE.InstancedMesh(
    new THREE.PlaneGeometry(0.06, 0.12),
    flatMat(0xffffff, { side: THREE.DoubleSide }),
    1600,
  );
  litter.name = "Serasah";
  const dummy = new THREE.Object3D();
  const soil = flatMat(0x665441, { roughness: 1 });
  let n = 0;
  for (const [x, z, h] of [...site.ornamentals, ...site.trees.slice(0, 11)]) {
    const y = plantHeight(x, z);
    const base = cyl(h * 0.083, h * 0.11, 0.03, soil, x, y, z, 11, { cast: false });
    base.scale.z = 0.82;
    plants.add(base);
    for (let j = 0; j < 90; j++) {
      const angle = rng() * Math.PI * 2,
        r = Math.sqrt(rng()) * Math.min(h * 0.33, 2.4);
      const px = x + Math.sin(angle) * r,
        pz = z + Math.cos(angle) * r;
      if (pz > 28 || (h < 5 && !site.beds.some((p) => containsXZ(p, px, pz)))) continue;
      dummy.position.set(px, y + 0.022, pz);
      dummy.rotation.set(-Math.PI / 2, 0, rng() * Math.PI);
      dummy.scale.setScalar(0.34 + rng() * 0.65);
      dummy.updateMatrix();
      litter.setMatrixAt(n, dummy.matrix);
      litter.setColorAt(n++, new THREE.Color([0x9d7136, 0xb1a456, 0x796636, 0x756f37][j % 4]));
    }
  }
  litter.count = n;
  litter.receiveShadow = true;
  plants.add(litter);
  return plants;
}

export function plantHeight(x, z) {
  const y = exteriorHeight(x, z);
  return y === site.grade ? y - 0.03 : y;
}
