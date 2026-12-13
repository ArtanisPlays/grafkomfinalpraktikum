import * as THREE from "three";
import { metricIfFlagged } from "./geomUtils.js";
import { flatMat, box, card, cyl, rod } from "./geomUtils.js";
import { site } from "./site/layout.js";
import { signBoardTexture } from "./site/textures.js";
function createGroundedBox(w, h, d, material, x, bottomY, z, { castShadow = true, receiveShadow = true } = {}) {
  const mesh = new THREE.Mesh(
    metricIfFlagged(new THREE.BoxGeometry(w, h, d), material, x, bottomY + h / 2, z),
    material,
  );
  mesh.position.set(x, bottomY + h / 2, z);
  mesh.castShadow = castShadow;
  mesh.receiveShadow = receiveShadow;
  return mesh;
}

/**
 * Procedural sorting label CanvasTexture for wheeled trash bins.
 */
function createBinDecalTexture({
  bg = "#2d7a47",
  border = "#e8f5e9",
  title = "ORGANIK",
  subtitle = "SISA MAKANAN",
  style = "its",
} = {}) {
  const canvas = document.createElement("canvas");
  canvas.width = 192;
  canvas.height = 256;
  const ctx = canvas.getContext("2d");

  if (style === "krisbow") {
    ctx.fillStyle = "rgba(0,0,0,0)";
    ctx.clearRect(0, 0, 192, 256);
    ctx.strokeStyle = "rgba(255,255,255,0.8)";
    ctx.lineWidth = 5;
    ctx.strokeRect(24, 34, 144, 150);

    ctx.fillStyle = "rgba(255,255,255,0.88)";
    ctx.font = "bold 20px Arial, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(title, 96, 62);

    // Simple person + bin icon
    ctx.beginPath();
    ctx.arc(118, 92, 10, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillRect(108, 106, 18, 38);
    ctx.fillRect(62, 124, 28, 38);
    ctx.beginPath();
    ctx.arc(82, 106, 5, 0, Math.PI * 2);
    ctx.fill();
  } else {
    ctx.fillStyle = bg;
    ctx.fillRect(12, 12, 168, 232);
    ctx.strokeStyle = border;
    ctx.lineWidth = 6;
    ctx.strokeRect(18, 18, 156, 220);

    ctx.fillStyle = "#ffffff";
    ctx.textAlign = "center";
    ctx.font = "bold 13px Arial, sans-serif";
    ctx.fillText("ITS NOL SAMPAH 2029", 96, 44);

    ctx.font = "bold 18px Arial, sans-serif";
    ctx.fillText(title, 96, 74);

    // Inner pictogram box
    ctx.fillStyle = "rgba(255,255,255,0.18)";
    ctx.fillRect(36, 92, 120, 96);
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 3;
    ctx.strokeRect(36, 92, 120, 96);

    ctx.fillStyle = "#ffffff";
    ctx.beginPath();
    ctx.arc(96, 140, 22, 0, Math.PI * 2);
    ctx.stroke();

    ctx.font = "bold 12px Arial, sans-serif";
    ctx.fillText(subtitle, 96, 214);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

function createWheeledBin({
  bodyColor = "#2e8b57",
  lidColor = null,
  decalTex = null,
  openLid = false,
  tiltAngle = 0,
  outdoorMats,
}) {
  const bin = new THREE.Group();
  bin.name = "Tempat sampah";
  const bodyMat = new THREE.MeshStandardMaterial({
    color: bodyColor,
    roughness: 0.52,
    metalness: 0.04,
  });
  const topLidMat = lidColor
    ? new THREE.MeshStandardMaterial({ color: lidColor, roughness: 0.48, metalness: 0.04 })
    : bodyMat;

  // Tapered rectangular bin body via 4-sided cylinder scaled into a 0.48 x 0.52m footprint
  const bodyH = 0.84;
  const bodyGeo = new THREE.CylinderGeometry(0.32, 0.25, bodyH, 4, 1);
  bodyGeo.rotateY(Math.PI / 4);
  bodyGeo.scale(1.02, 1.0, 1.08);
  const body = new THREE.Mesh(bodyGeo, bodyMat);
  body.position.y = 0.08 + bodyH / 2;
  body.castShadow = true;
  body.receiveShadow = true;
  bin.add(body);

  // Upper collar rim around the mouth
  const rim = createGroundedBox(0.5, 0.055, 0.53, bodyMat, 0, 0.08 + bodyH - 0.04, 0);
  bin.add(rim);

  // Hinged lid (or open interior bag peeking out)
  if (openLid) {
    const bagMat = new THREE.MeshStandardMaterial({ color: "#d63344", roughness: 0.45, metalness: 0.05 });
    const bag = new THREE.Mesh(new THREE.DodecahedronGeometry(0.18, 1), bagMat);
    bag.scale.set(1.1, 0.55, 1.15);
    bag.position.set(0, 0.08 + bodyH - 0.02, 0);
    bag.castShadow = true;
    bin.add(bag);
  } else {
    const lidGroup = new THREE.Group();
    lidGroup.position.set(0, 0.08 + bodyH + 0.015, 0);
    lidGroup.add(createGroundedBox(0.52, 0.04, 0.55, topLidMat, 0, 0, 0));
    lidGroup.add(createGroundedBox(0.34, 0.035, 0.36, topLidMat, 0, 0.038, 0.02));
    // Rear hinge knuckles
    lidGroup.add(createGroundedBox(0.32, 0.045, 0.06, topLidMat, 0, -0.01, -0.27));
    bin.add(lidGroup);
  }

  // Rear axle + two rubber wheels + front support feet
  const wheelGeo = new THREE.CylinderGeometry(0.095, 0.095, 0.045, 16);
  wheelGeo.rotateZ(Math.PI / 2);
  for (const side of [-1, 1]) {
    const wheel = new THREE.Mesh(wheelGeo, outdoorMats.rubberWheel);
    wheel.position.set(side * 0.23, 0.095, -0.22);
    wheel.castShadow = true;
    bin.add(wheel);

    // Front support foot
    bin.add(createGroundedBox(0.07, 0.08, 0.07, bodyMat, side * 0.14, 0, 0.15));
  }
  const axle = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 0.48, 8), outdoorMats.steelAxle);
  axle.rotation.z = Math.PI / 2;
  axle.position.set(0, 0.095, -0.22);
  bin.add(axle);

  // Front decal sticker
  if (decalTex) {
    const decalMat = new THREE.MeshStandardMaterial({
      map: decalTex,
      transparent: true,
      roughness: 0.45,
      metalness: 0.02,
    });
    const decal = new THREE.Mesh(new THREE.PlaneGeometry(0.24, 0.32), decalMat);
    // Positioned slightly proud of front sloped face (which slopes from z=0.19 at bottom to 0.245 at top)
    decal.position.set(0, 0.52, 0.232);
    decal.rotation.x = -0.085;
    bin.add(decal);
  }

  if (tiltAngle !== 0) {
    bin.rotation.z = tiltAngle;
  }

  return bin;
}

/**
 * Creates a round cylindrical blue outdoor bin with domed lid (seen near the west lawn tip).
 */
function createRoundOutdoorBin(color = "#1f6fb8") {
  const bin = new THREE.Group();
  bin.name = "Tempat sampah";
  const mat = new THREE.MeshStandardMaterial({ color, roughness: 0.48, metalness: 0.05 });

  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.21, 0.78, 18), mat);
  body.position.y = 0.39;
  body.castShadow = true;
  body.receiveShadow = true;
  bin.add(body);

  const rim = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.27, 0.05, 18), mat);
  rim.position.y = 0.78;
  rim.castShadow = true;
  bin.add(rim);

  const lid = new THREE.Mesh(new THREE.SphereGeometry(0.26, 18, 10, 0, Math.PI * 2, 0, Math.PI * 0.42), mat);
  lid.scale.y = 0.45;
  lid.position.y = 0.79;
  lid.castShadow = true;
  bin.add(lid);

  return bin;
}

function buildTrashBins(outdoorMats) {
  const group = new THREE.Group();
  group.name = "TrashBins";

  const decals = {
    organik: createBinDecalTexture({ bg: "#267347", title: "SISA MAKANAN", subtitle: "HANYA ORGANIK" }),
    asrama: createBinDecalTexture({ bg: "#a44225", title: "ASRAMA ITS", subtitle: "RESIDU" }),
    elektronik: createBinDecalTexture({ bg: "#8c242b", title: "ELEKTRONIK", subtitle: "LIMBAH B3" }),
    kertas: createBinDecalTexture({ bg: "#1d4b8f", title: "KERTAS & DUS", subtitle: "BERSIH & KERING" }),
    krisbow: createBinDecalTexture({ title: "KRISBOW", style: "krisbow" }),
  };

  const sorted = ["organik", "asrama", "elektronik", "kertas"];
  const colors = [0x20674d, 0xac4a34, 0x93373c, 0x22447e];
  for (let i = 0; i < 4; i++) {
    const sortedBin = createWheeledBin({ bodyColor: colors[i], decalTex: decals[sorted[i]], outdoorMats });
    sortedBin.position.set(20.68, 0, -8.8 + 0.64 * i);
    sortedBin.rotation.y = -Math.PI / 2;
    group.add(sortedBin);
  }
  for (const [i, [x, color]] of [
    [10.9, 0x1a543f],
    [10.2, 0x376749],
    [9.5, 0x285847],
    [8.8, 0xd1972a],
    [1.87, 0x236343],
    [-3.93, 0x5b6569],
  ].entries()) {
    const bin = createWheeledBin({
      bodyColor: color,
      lidColor: i >= 2 ? 0xc69734 : null,
      openLid: i === 1,
      decalTex: decals.krisbow,
      outdoorMats,
    });
    bin.position.set(x, site.grade, 8.96);
    bin.rotation.y = Math.PI;
    group.add(bin);
  }
  for (const z of [10, 10.64]) {
    const bin = createRoundOutdoorBin();
    bin.position.set(12.4, site.grade, z);
    group.add(bin);
  }
  return group;
}

function streetLight(steel, lens) {
  const g = new THREE.Group();
  g.name = "Lampu jalan";
  g.add(cyl(0.13, 0.17, 0.55, steel, 0, 0.275, 0), cyl(0.05, 0.085, 5.3, steel, 0, 2.7, 0));
  g.add(rod([0, 5.3, 0], [0, 5.8, -0.72], 0.045, steel), rod([0, 5.8, -0.72], [0, 5.8, -1.22], 0.045, steel));
  g.add(box(0.32, 0.13, 0.64, steel, 0, 5.82, -1.4), box(0.28, 0.05, 0.55, lens, 0, 5.74, -1.4));
  return g;
}

export function createOutdoor(materials, nightLights) {
  const group = new THREE.Group();
  group.name = "Perlengkapan luar";
  const steel = flatMat(0xa7abac, { roughness: 0.46, metalness: 0.6 });
  group.add(buildTrashBins({ steelAxle: steel, rubberWheel: flatMat(0x1d1f24) }));
  const lens = new THREE.MeshStandardMaterial({ emissive: 0xffdfb9 });
  materials.registerNightGlow(lens, 0.03, 5);
  for (const [x, z] of site.lamps) {
    const light = streetLight(steel, lens);
    light.position.set(x, site.bank, z);
    group.add(light);
    nightLights.push([x, site.bank + 5.5, z - 1.4]);
  }
  for (const [x, z, office] of site.signs) {
    const sign = new THREE.Group();
    sign.name = office ? "Penunjuk arah" : "Gedung F";
    sign.position.set(x, site.grade, z);
    const w = office ? 1.22 : 0.72,
      h = office ? 0.8 : 0.25,
      y = office ? 2.35 : 1.37;
    const face = new THREE.MeshStandardMaterial({ map: signBoardTexture(materials, office), roughness: 0.64 });
    sign.add(cyl(0.035, 0.04, y, steel, 0, y / 2, 0));
    sign.add(box(w, h, 0.06, flatMat(0x23705d), 0, y, -0.07), card(w, h, face, 0, y, -0.104, Math.PI));
    group.add(sign);
  }
  return group;
}
