import * as THREE from "three";
import { box, card, cyl, flatMat, rod } from "../geomUtils.js";
import { clayRoofTexture, facadeTextures, rosterWallTexture } from "./textures.js";
import { site } from "./layout.js";

const wall = flatMat(0xece7d8),
  trim = flatMat(0xfff9ec),
  column = flatMat(0xb0afa6);
const rail = flatMat(0x334864, { metalness: 0.4 });
const steel = flatMat(0x324f70, { metalness: 0.45 });
const sheet = flatMat(0x686e73, { metalness: 0.4, roughness: 0.58 });

function roof(length, depth, rise, y, mat) {
  const group = new THREE.Group();
  group.name = "Atap";
  const half = depth / 2;
  for (const side of [-1, 1]) {
    const panel = box(length, 0.14, Math.hypot(half, rise), mat, 0, y + rise / 2, (side * half) / 2);
    panel.rotation.x = side * Math.atan2(rise, half);
    group.add(panel, box(length, 0.18, 0.09, trim, 0, y, side * half));
  }
  group.add(box(length, 0.16, 0.25, mat, 0, y + rise, 0));
  return group;
}

function dormitory({ name, x, z, yaw, length, depth, floors }, facade, clay) {
  const group = new THREE.Group();
  group.name = name;
  group.position.set(x, site.grade, z);
  group.rotation.y = yaw;
  const story = 3.35,
    h = story * floors,
    bays = Math.round(length / 4);
  const shell = box(length, h, depth - 1.6, wall, 0, h / 2, -0.8);
  shell.name = "Dinding";
  group.add(
    shell,
    card(length, h, facade, 0, h / 2, depth / 2 - 1.58),
    card(length, h, facade, 0, h / 2, -depth / 2 - 0.02, Math.PI),
  );
  const balcony = new THREE.Group();
  balcony.name = "Balkon";
  for (let f = 1; f < floors; f++) {
    const y = story * f;
    balcony.add(box(length, 0.22, 1.9, trim, 0, y, depth / 2 - 0.72));
    balcony.add(box(length, 0.84, 0.14, trim, 0, y + 0.5, depth / 2));
    balcony.add(box(length, 0.06, 0.08, rail, 0, y + 1.14, depth / 2));
    for (let i = 0; i < bays * 3; i++)
      balcony.add(box(0.045, 0.24, 0.045, rail, (i * length) / (bays * 3) - length / 2, y + 1, depth / 2));
  }
  for (let k = 0; k <= bays; k++)
    balcony.add(cyl(0.17, 0.17, h, column, (k / bays - 0.5) * (length - 0.4), h / 2, depth / 2, 8));
  group.add(balcony, box(length + 0.8, 0.28, depth + 0.9, trim, 0, h, 0));
  const rise = depth * 0.26;
  const gable = new THREE.Shape([
    new THREE.Vector2(-depth / 2, 0),
    new THREE.Vector2(depth / 2, 0),
    new THREE.Vector2(0, rise),
  ]);
  for (const s of [-1, 1]) {
    const end = new THREE.Mesh(new THREE.ShapeGeometry(gable), wall);
    end.position.set((s * length) / 2, h, 0);
    end.rotation.y = (s * Math.PI) / 2;
    group.add(end);
  }
  group.add(roof(length + 1.2, depth + 1.6, rise, h + 0.18, clay));
  return group;
}

function coveredWay([name, x, z, length, width, yaw], clay) {
  const g = new THREE.Group();
  g.name = name;
  g.position.set(x, site.grade, z);
  g.rotation.y = yaw;
  const shed = name.startsWith("Parkir"),
    bike = name === "Parkir sepeda";
  const h = shed ? 2.55 : 3.25,
    count = Math.ceil(length / 4);
  const material = bike ? steel : shed ? flatMat(0x638059, { metalness: 0.3 }) : column;
  g.add(roof(length, width, shed ? 0.5 : 0.8, h, shed ? sheet : clay));
  if (!shed) g.add(box(length, 0.13, width - 0.4, wall, 0, 0.05, 0));
  for (let i = 0; i <= count; i++) {
    const u = (i / count - 0.5) * (length - 0.4);
    for (const side of [-1, 1]) {
      const v = side * (width / 2 - 0.25);
      g.add(cyl(shed ? 0.065 : 0.14, shed ? 0.065 : 0.14, h, material, u, h / 2, v, 8));
      if (shed) g.add(rod([u, h - 0.8, v], [u, h, v - side * 0.8], 0.045, material));
      if (bike && side === 1 && i > 0 && i !== 7) {
        const span = (length - 0.4) / count;
        for (let j = 1; j <= 5; j++) g.add(box(span, 0.018, 0.018, steel, u - span / 2, j * 0.22, v));
        for (let j = 1; j < 24; j++) g.add(box(0.014, 1.16, 0.014, steel, u - (j * span) / 24, 0.59, v));
      }
    }
    g.add(box(0.09, 0.13, width, material, u, h - 0.1, 0));
  }
  return g;
}

export function createBuildings(materials) {
  const group = new THREE.Group();
  group.name = "Bangunan sekitar";
  const clay = new THREE.MeshStandardMaterial({ map: clayRoofTexture(materials), roughness: 0.88 });
  clay.userData.metricUV = true;
  const facades = new Map();
  for (const layout of site.buildings) {
    const { floors, length } = layout;
    const bays = Math.round(length / 3.6);
    const key = bays + "-" + floors;
    if (!facades.has(key)) {
      const textures = facadeTextures(materials, { bays, floors, seed: length * 5 });
      const facade = new THREE.MeshStandardMaterial({ ...textures, emissive: 0xffedbf, roughness: 0.74 });
      materials.registerNightGlow(facade, 0, 1.3);
      facades.set(key, facade);
    }
    group.add(dormitory(layout, facades.get(key), clay));
  }
  for (const cover of site.covers) group.add(coveredWay(cover, clay));
  const vent = new THREE.MeshStandardMaterial({ map: rosterWallTexture(materials) });
  vent.map.repeat.set(2, 1);
  group.add(box(6.6, 1.75, 0.17, vent, 26, site.grade + 0.875, -14.8));
  return group;
}
