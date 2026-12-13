import * as THREE from "three";
import { createGrassTexture, createCanvasTexture } from "../materials.js";
import { applyMetricUV, box, flatMat } from "../geomUtils.js";
import { registerAnimator } from "../animation.js";
import { createRng } from "../noise.js";
import { site } from "./layout.js";
import { asphaltTexture, createHexPaverTexture, createRiverStoneTexture } from "./textures.js";

const { grade, bank } = site;
const vectorPath = (points) => points.map(([x, z]) => new THREE.Vector2(x, -z));
const rectangle = (a, b, c, d) => [
  [a, c],
  [b, c],
  [b, d],
  [a, d],
];

function surface(points, y, mat, holes = []) {
  const shape = new THREE.Shape(vectorPath(points));
  shape.holes = holes.map((path) => new THREE.Path(vectorPath(path)));
  const geometry = new THREE.ShapeGeometry(shape).rotateX(-Math.PI / 2);
  applyMetricUV(geometry);
  const mesh = new THREE.Mesh(geometry, mat);
  mesh.position.y = y;
  mesh.receiveShadow = true;
  return mesh;
}

function pavement() {
  // Interlocking 20 x 10 cm herringbone. Draw beyond each edge to wrap the bond.
  const rng = createRng(321);
  const tile = createCanvasTexture(768, 768, (ctx) => {
    ctx.fillStyle = "#69655b";
    ctx.fillRect(0, 0, 768, 768);
    for (let i = -2; i < 25; i++)
      for (let j = -2; j < 25; j++) {
        const k = (i - j + 28) % 4;
        if (k !== 0 && k !== 3) continue;
        const v = 121 + rng() * 31;
        const w = k === 0 ? 64 : 32,
          h = 96 - w;
        const x = i * 32,
          y = j * 32;
        ctx.fillStyle = "#aaa597";
        ctx.fillRect(x + 1, y + 1, w - 2, h - 2);
        ctx.fillStyle = `rgb(${v + 4},${v + 1},${v - 6})`;
        ctx.fillRect(x + 2, y + 2, w - 3, h - 3);
      }
    for (let i = 0; i < 56000; i++) {
      ctx.fillStyle = rng() < 0.5 ? "#32271525" : "#fff8e51f";
      ctx.fillRect(rng() * 768, rng() * 768, 2, 2);
    }
  });
  tile.wrapS = tile.wrapT = THREE.RepeatWrapping;
  tile.repeat.setScalar(1 / 2.4);
  return textured(tile, 0.009);
}

function textured(map, relief = 0) {
  const m = new THREE.MeshStandardMaterial({ map, roughness: 0.91, bumpMap: relief ? map : null, bumpScale: relief });
  m.userData.metricUV = true;
  return m;
}

function edge(a, b, width, height, top, mat) {
  const dx = b[0] - a[0],
    dz = b[1] - a[1];
  const piece = box(
    Math.hypot(dx, dz) + 0.008,
    height,
    width,
    mat,
    (a[0] + b[0]) / 2,
    top - height / 2,
    (a[1] + b[1]) / 2,
  );
  piece.rotation.y = -Math.atan2(dz, dx);
  return piece;
}

function lake(points, grass, water) {
  const group = new THREE.Group();
  group.name = "Kolam";
  const center = new THREE.Box2().setFromPoints(vectorPath(points)).getCenter(new THREE.Vector2());
  const ring = [];
  for (let i = 0; i < points.length; i++) {
    const [x, z] = points[i],
      [u, v] = points[(i + 1) % points.length];
    const a = [x, grade - 0.03, z],
      b = [u, grade - 0.03, v];
    const bottom = ([x, , z]) => [x + (center.x - x) * 0.045, site.water - 0.06, z - (center.y + z) * 0.045];
    ring.push(...a, ...b, ...bottom(a), ...b, ...bottom(b), ...bottom(a));
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(ring, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(new Float32Array((ring.length / 3) * 2), 2));
  geo.computeVertexNormals();
  const slope = new THREE.Mesh(applyMetricUV(geo), grass);
  slope.receiveShadow = true;
  const lower = points.map(([x, z]) => [x + (center.x - x) * 0.044, z - (center.y + z) * 0.044]);
  group.add(slope, surface(lower, site.water, water));
  return group;
}

export function createTerrain() {
  const terrain = new THREE.Group();
  terrain.name = "Terrain";
  const grass = textured(createGrassTexture());
  grass.side = THREE.DoubleSide;
  const paved = pavement();
  const hex = textured(createHexPaverTexture(), 0.012);
  hex.map.repeat.set(1 / 2.4, 1 / 2.08);
  const stone = textured(createRiverStoneTexture());
  stone.map.wrapT = THREE.RepeatWrapping;
  stone.map.repeat.set(1 / 2.8, 1 / 0.72);
  const asphalt = textured(asphaltTexture({ createCanvasTexture }, false));
  asphalt.map.repeat.setScalar(1 / 4);
  const curb = flatMat(0x878378, { roughness: 0.95 });
  const ripple = asphaltTexture({ createCanvasTexture }, false);
  ripple.repeat.set(0.1, 0.035);
  const water = new THREE.MeshStandardMaterial({
    color: 0x366c69,
    metalness: 0.18,
    roughness: 0.26,
    bumpMap: ripple,
    bumpScale: 0.03,
  });
  registerAnimator((t) => {
    ripple.offset.y = t * 0.012;
  });
  terrain.add(surface(rectangle(-260, 260, -260, 260), grade - 0.03, grass, site.ponds));
  for (const pond of site.ponds) terrain.add(lake(pond, grass, water));

  const paths = new THREE.Group();
  paths.name = "Pelataran";
  for (const [i, r] of site.paving.entries()) {
    paths.add(surface(rectangle(...r), grade, [2, 3, 4, 5].includes(i) ? hex : paved));
  }
  for (const polygon of site.beds) {
    const lawn = surface(polygon, grade + 0.09, grass);
    paths.add(lawn);
    polygon.forEach((a, i) => paths.add(edge(a, polygon[(i + 1) % polygon.length], 0.105, 0.14, grade + 0.12, curb)));
  }
  for (const [x, z] of site.wells) {
    const size = 1.85;
    paths.add(box(size, 0.08, size, grass, x, grade, z, { cast: false }));
    for (const side of [-1, 1]) {
      paths.add(box(size, 0.13, 0.08, curb, x, grade + 0.04, z + (side * size) / 2));
      paths.add(box(0.08, 0.13, size, curb, x + (side * size) / 2, grade + 0.04, z));
    }
  }
  paths.add(box(49, bank - grade + 0.04, 11, grass, 0.5, (bank + grade - 0.04) / 2, 22.65, { cast: false }));
  paths.add(box(49, 0.41, 0.23, stone, 0.5, bank - 0.205, 17.12), box(49, 0.055, 0.27, curb, 0.5, bank + 0.012, 17.12));
  // Recessed strip beside the bicycle shelter with concrete covers at the crossing.
  paths.add(box(28, 0.014, 0.38, flatMat(0x373934), -3, grade + 0.003, -15.6));
  for (const z of [-15.86, -15.34]) paths.add(box(28, 0.11, 0.14, curb, -3, grade + 0.04, z));
  for (let i = 0; i < 6; i++) paths.add(box(0.37, 0.09, 0.47, curb, 6 + i * 0.39, grade + 0.04, -15.6));

  const roads = new THREE.Group();
  roads.name = "Jalan";
  site.streets.forEach((points, i) => {
    // Joined cross sections keep the changing direction continuous at each bend.
    const side = (sign) =>
      points.map(([x, z], k) => {
        const a = points[Math.max(0, k - 1)],
          b = points[Math.min(points.length - 1, k + 1)];
        const angle = Math.atan2(b[1] - a[1], b[0] - a[0]);
        const r = (sign * site.widths[i]) / 2;
        return [x - r * Math.sin(angle), z + r * Math.cos(angle)];
      });
    roads.add(surface([...side(1), ...side(-1).reverse()], grade + 0.008 + i * 0.004, asphalt));
  });
  // Edge markings on the divided entrance road.
  for (const z of [5.1, 14.9])
    for (let x = -85; x < -49; x += 1.6) {
      roads.add(
        box(
          1.6,
          0.15,
          0.2,
          flatMat(Math.round(x / 1.6) % 2 ? 0xeee8dc : 0x444848),
          x,
          grade + 0.08,
          z - (x + 65) * 0.03,
        ),
      );
    }
  terrain.add(roads, paths);
  return terrain;
}

export function containsXZ(polygon, x, z) {
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const [a, b] = polygon[i],
      [c, d] = polygon[j];
    if (b > z !== d > z && x < ((c - a) * (z - b)) / (d - b) + a) inside = !inside;
  }
  return inside;
}

export function exteriorHeight(x, z) {
  if (site.wells.some(([u, v]) => Math.abs(x - u) < 0.94 && Math.abs(z - v) < 0.94)) return grade + 0.04;
  if (z > 17 && z < 28.15 && x >= -24 && x <= 25) return bank;
  if (site.beds.some((b) => containsXZ(b, x, z))) return grade + 0.09;
  return grade;
}
