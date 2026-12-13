import * as THREE from "three";
import { registerAnimator, markDynamic } from "./animation.js";
import { createRng } from "./noise.js";
import { createTerrain } from "./site/terrain.js";
import { createPlants } from "./site/plants.js";
import { createBuildings } from "./site/buildings.js";
import { createVehicles } from "./site/vehicles.js";
import { createTrees } from "./pohonModel.js";
import { createOutdoor } from "./outdoor.js";
import { mergeStaticMeshes } from "./optimize.js";

function createBirds() {
  const rng = createRng(393);
  const material = new THREE.MeshBasicMaterial({ color: 0x25343b, side: THREE.DoubleSide });
  const flock = new THREE.Group();
  flock.name = "Birds";
  markDynamic(flock);
  const wingGeo = new THREE.BufferGeometry();
  wingGeo.setAttribute("position", new THREE.Float32BufferAttribute([0, 0, 0.08, 0, 0, -0.1, 0.42, 0, -0.04], 3));
  wingGeo.computeVertexNormals();
  const birds = [];
  for (let i = 0; i < 7; i++) {
    const bird = new THREE.Group();
    const l = new THREE.Mesh(wingGeo, material);
    const r = new THREE.Mesh(wingGeo, material);
    r.scale.x = -1;
    bird.add(l, r);
    flock.add(bird);
    birds.push({
      bird,
      l,
      r,
      radius: 16 + rng() * 22,
      speed: 0.16 + rng() * 0.1,
      phase: rng() * 6.28,
      y: 15 + rng() * 9,
      cx: -4 + rng() * 16,
      cz: -4 + rng() * 10,
      flap: 7 + rng() * 4,
    });
  }
  registerAnimator((time) => {
    for (const b of birds) {
      const a = time * b.speed + b.phase;
      b.bird.position.set(
        b.cx + Math.cos(a) * b.radius,
        b.y + Math.sin(a * 2.3) * 1.2,
        b.cz + Math.sin(a) * b.radius * 0.8,
      );
      b.bird.rotation.y = -a + Math.PI;
      const glide = Math.sin(time * 0.4 + b.phase) > 0.55 ? 0.15 : 1;
      const f = Math.sin(time * b.flap + b.phase) * 0.75 * glide;
      b.l.rotation.z = f;
      b.r.rotation.z = -f;
      b.bird.rotation.z = 0.25;
    }
  });
  return flock;
}

export function createSurroundings(materials, trees) {
  const group = new THREE.Group();
  group.name = "Environment";
  const lights = [];
  group.userData.nightLights = lights;
  group.userData.noMerge = true;
  const terrain = createTerrain();
  const buildings = createBuildings(materials);
  const vehicles = createVehicles();
  const plants = createPlants(!trees);
  const outdoor = createOutdoor(materials, lights);
  for (const sector of [terrain, buildings, vehicles, plants, outdoor]) {
    // Bake in world coordinates within each independent visibility group.
    sector.traverse((node) => {
      if (node.isGroup && node.parent && node.name) {
        const duplicates = node.parent.children.filter((sibling) => sibling.name === node.name);
        if (duplicates.length > 1)
          duplicates.forEach((item, i) => {
            item.name += " " + (i + 1);
          });
      }
    });
    mergeStaticMeshes(sector, { indexParts: true });
    group.add(sector);
  }
  if (trees) plants.add(createTrees(trees));
  group.add(createBirds());
  group.traverse((o) => o.layers.set(1));
  return group;
}
