import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { box, cyl, flatMat, rod } from "../geomUtils.js";
import { site } from "./layout.js";

const rubber = flatMat(0x202327);
const metal = flatMat(0xb7b9b6, { metalness: 0.6, roughness: 0.38 });
const glass = flatMat(0x2c3e48, { metalness: 0.45, roughness: 0.16, envMapIntensity: 1.4 });
const paint = flatMat(0xebece6, { roughness: 0.36 });
const tail = flatMat(0xb13022);

function shell(w, h, d, mat, y, z, r = 0.09) {
  const mesh = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 2, r), mat);
  mesh.position.set(0, y, z);
  mesh.castShadow = mesh.receiveShadow = true;
  return mesh;
}

function wheel(x, z, r, bike = false) {
  const group = new THREE.Group();
  group.position.set(x, r, z);
  const tire = new THREE.Mesh(
    new THREE.TorusGeometry(r * (bike ? 0.92 : 0.75), r * (bike ? 0.08 : 0.25), 6, 16),
    rubber,
  );
  tire.rotation.y = Math.PI / 2;
  tire.castShadow = true;
  group.add(tire);
  if (bike) {
    for (let i = 0; i < 5; i++) {
      const a = (i * Math.PI) / 5,
        v = r * Math.sin(a),
        u = r * Math.cos(a);
      group.add(rod([0, u, v], [0, -u, -v], 0.005, metal, { radial: 3 }));
    }
  } else {
    const hub = cyl(r * 0.61, r * 0.61, 0.16, metal, 0, 0, 0, 14);
    hub.rotation.z = Math.PI / 2;
    group.add(hub);
    const cap = cyl(r * 0.23, r * 0.23, 0.17, rubber, 0, 0, 0, 8);
    cap.rotation.z = Math.PI / 2;
    group.add(cap);
  }
  return group;
}

// Taper the upper glazing toward the roof and rake the windscreen.
function cabin(pickup, body) {
  const cabin = new THREE.Group();
  cabin.name = "Kabin";
  const z = pickup ? -1.33 : 0.14,
    length = pickup ? 1.39 : 3.45;
  const y = pickup ? 1.46 : 1.31;
  const windscreen = shell(1.64, 0.66, length, glass, y, z, 0.12);
  const pos = windscreen.geometry.attributes.position;
  const rake = pickup ? 0.13 : 0.63;
  for (let i = 0; i < pos.count; i++) {
    const dz = pos.getZ(i);
    const t = (pos.getY(i) + 0.33) / 0.66;
    pos.setX(i, pos.getX(i) * (1 - 0.11 * t));
    pos.setZ(i, dz - ((t * dz) / length) * (dz < 0 ? 2 * rake : rake * 0.6));
  }
  windscreen.geometry.computeVertexNormals();
  cabin.add(windscreen, shell(1.53, 0.115, length - 1.3 * rake, body, y + 0.33, z + 0.35 * rake));
  for (const side of [-1, 1]) {
    for (const end of [-1, 1]) {
      const start = z + end * (length / 2 - 0.08);
      cabin.add(
        rod(
          [side * 0.795, y - 0.27, start],
          [side * 0.705, y + 0.32, start - end * (end < 0 ? rake : rake * 0.3)],
          0.05,
          body,
        ),
      );
    }
    if (!pickup)
      for (const offset of [-0.25, 0.9])
        cabin.add(rod([side * 0.82, 1, offset], [side * 0.73, 1.6, offset + 0.05], 0.055, rubber));
  }
  return cabin;
}

function vehicle(pickup) {
  const g = new THREE.Group();
  g.name = pickup ? "Pikap" : "Mobil";
  const body = pickup ? paint : flatMat(0x555d60, { roughness: 0.31, metalness: 0.32 });
  g.add(cabin(pickup, body));
  g.add(box(1.43, 0.23, 4, rubber, 0, 0.43, 0));
  g.add(shell(1.72, pickup ? 0.87 : 0.66, pickup ? 1.6 : 4.25, body, 0.76, pickup ? -1.3 : 0, 0.16));
  g.add(box(0.46, 0.14, 0.035, rubber, 0, 0.5, 2.16));
  if (!pickup) g.add(shell(1.7, 0.32, 1.18, body, 0.9, -1.56, 0.14));
  for (let j = 0; j < 3; j++) g.add(box(0.76, 0.023, 0.02, metal, 0, 0.65 + j * 0.055, -2.155));
  g.add(box(1.72, 0.15, 0.13, rubber, 0, 0.43, -2.12), box(0.78, 0.23, 0.04, rubber, 0, 0.71, -2.125));
  if (pickup) {
    g.add(box(1.78, 0.14, 2.62, metal, 0, 0.72, 0.82), box(1.79, 0.45, 0.06, paint, 0, 0.95, 2.1));
    g.add(box(1.68, 0.07, 0.04, tail, 0, 1, 2.14));
    for (let j = -3; j <= 3; j++) g.add(box(0.044, 0.8, 0.05, metal, j * 0.26, 1.2, -0.46));
    g.add(box(1.63, 0.055, 0.06, metal, 0, 1.6, -0.46));
  }
  for (const s of [-1, 1]) {
    g.add(wheel(0.79 * s, 1.36, 0.32), wheel(0.79 * s, -1.38, 0.32));
    g.add(box(0.37, 0.21, 0.06, paint, 0.62 * s, 0.77, -2.1), box(0.31, 0.17, 0.09, tail, 0.66 * s, 0.56, 2.1));
    g.add(box(0.2, 0.16, 0.14, rubber, 0.94 * s, 1.29, -1.73));
    g.add(box(0.035, 0.045, 0.18, rubber, s * 0.867, 0.95, pickup ? -0.77 : -0.39));
    if (!pickup)
      g.add(box(0.035, 0.045, 0.18, metal, s * 0.867, 0.95, 0.8), box(0.04, 0.08, 3.7, rubber, s * 0.844, 0.51, 0));
    for (const z of [-1.38, 1.36]) {
      const arch = new THREE.Mesh(new THREE.TorusGeometry(0.35, 0.045, 5, 14, Math.PI), body);
      arch.rotation.y = Math.PI / 2;
      arch.position.set(0.88 * s, 0.32, z);
      g.add(arch);
    }
    if (pickup) {
      g.add(box(0.08, 0.45, 2.6, paint, s * 0.85, 0.95, 0.8));
      for (const y of [0.85, 1.03, 1.16]) g.add(box(0.09, 0.03, 2.65, paint, s * 0.85, y, 0.8));
    }
  }
  return g;
}

function twoWheeler(bike = false, cart = false) {
  const g = new THREE.Group();
  g.name = bike ? "Sepeda" : cart ? "Motor bak" : "Motor";
  const r = bike ? 0.32 : 0.27;
  g.add(wheel(0, -0.6, r, bike));
  if (!cart) g.add(wheel(0, 0.6, r, bike));
  g.add(rod([0, r, -0.6], [0, 1, -0.38], 0.032, metal), rod([-0.29, 1, -0.38], [0.29, 1, -0.38], 0.025, rubber));
  const joints = [
    [0, 0.85, -0.42],
    [0, 0.37, 0.1],
    [0, 0.8, 0.25],
    [0, r, 0.6],
    [0, 0.37, 0.1],
  ];
  for (let i = 1; i < joints.length; i++) g.add(rod(joints[i - 1], joints[i], 0.028, metal));
  g.add(box(bike ? 0.18 : 0.37, 0.09, bike ? 0.26 : 0.69, rubber, 0, 0.8, 0.23));
  if (!bike)
    g.add(
      shell(0.4, 0.36, 0.86, rubber, 0.55, 0.23),
      shell(0.4, 0.43, 0.25, glass, 0.74, -0.5),
      box(0.25, 0.16, 0.11, paint, 0, 0.88, -0.64),
    );
  if (cart) {
    for (const side of [-1, 1]) {
      g.add(box(0.25, 0.1, 0.05, tail, side * 0.45, 0.61, 2.15));
      for (const z of [0.6, 1.36, 2.04]) g.add(box(0.045, 0.35, 0.05, flatMat(0x4c5357), side * 0.68, 0.8, z));
    }
    g.add(box(1.33, 0.15, 1.6, rubber, 0, 0.59, 1.3), box(1.33, 0.33, 0.07, rubber, 0, 0.8, 2.1));
    for (const side of [-1, 1])
      g.add(box(0.06, 0.33, 1.6, rubber, 0.64 * side, 0.8, 1.3), wheel(0.59 * side, 1.3, 0.27));
  }
  return g;
}

export function createVehicles() {
  const group = new THREE.Group();
  group.name = "Kendaraan";
  const place = (obj, [x, z], yaw = 0) => {
    obj.position.set(x, site.grade, z);
    obj.rotation.y = yaw;
    group.add(obj);
  };
  place(vehicle(true), site.pickup);
  place(twoWheeler(false, true), site.cart);
  for (const position of site.cars) place(vehicle(false), position);
  for (const position of site.scooters) place(twoWheeler(), position, 1.24);
  const bike = twoWheeler(true);
  for (const x of site.bikeXs) place(bike.clone(), [x, -19.5], 0.17);
  return group;
}
