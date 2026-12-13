import * as THREE from "three";
import { createRng } from "../noise.js";

export function createHexPaverTexture() {
  const size = 480;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext("2d");
  const rng = createRng(4021);

  ctx.fillStyle = "#484d54";
  ctx.fillRect(0, 0, size, size);

  const r = 16;
  const dx = r * 1.5;
  const dy = 24;

  for (let col = -1; col <= Math.ceil(size / dx) + 1; col++) {
    for (let row = -1; row <= Math.ceil(size / dy) + 1; row++) {
      const cx = col * dx;
      const cy = row * dy + (col % 2 !== 0 ? dy / 2 : 0);
      const shade = 119 + Math.floor(rng() * 38);

      ctx.beginPath();
      for (let k = 0; k < 6; k++) {
        const angle = (Math.PI / 3) * k;
        const px = cx + (r - 1.3) * Math.cos(angle);
        const py = cy + (r - 1.3) * Math.sin(angle);
        if (k === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.fillStyle = `rgb(${shade}, ${shade + 2}, ${shade + 5})`;
      ctx.fill();
      ctx.strokeStyle = "#68635b";
      ctx.lineWidth = 1.6;
      ctx.stroke();
    }
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

/**
 * Procedural river-stone masonry retaining wall texture (cream mortar + irregular dark/grey stones).
 */
export function createRiverStoneTexture() {
  const width = 512;
  const height = 128;
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  const rng = createRng(8842);

  // Weathered cream/grey mortar bed
  ctx.fillStyle = "#c9c4b8";
  ctx.fillRect(0, 0, width, height);

  for (let i = 0; i < 320; i++) {
    ctx.fillStyle = i % 2 === 0 ? "rgba(145,140,128,0.18)" : "rgba(230,226,215,0.2)";
    ctx.fillRect(rng() * width, rng() * height, 4 + rng() * 14, 3 + rng() * 8);
  }

  const stonePalette = ["#4b5056", "#5e6268", "#706b63", "#3e4247", "#847d72", "#555c63"];
  const cols = 14;
  const rows = 3;
  const cellW = width / cols;
  const cellH = height / rows;

  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const cx = (c + 0.5) * cellW + (rng() - 0.5) * 6;
      const cy = (r + 0.5) * cellH + (rng() - 0.5) * 4;
      const rx = cellW * (0.34 + rng() * 0.12);
      const ry = cellH * (0.32 + rng() * 0.12);
      const rot = (rng() - 0.5) * 0.6;

      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(rot);
      ctx.fillStyle = stonePalette[Math.floor(rng() * stonePalette.length)];
      ctx.beginPath();
      for (let k = 0; k < 8; k++) {
        const a = (k * Math.PI) / 4;
        const scale = 0.87 + rng() * 0.4;
        ctx.lineTo(Math.cos(a) * rx * scale, Math.sin(a) * ry * scale);
      }
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = "rgba(35, 35, 38, 0.45)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      // Subtle mineral highlight
      ctx.fillStyle = "rgba(255, 255, 255, 0.1)";
      ctx.beginPath();
      ctx.ellipse(-rx * 0.25, -ry * 0.25, rx * 0.45, ry * 0.3, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.repeat.set(8, 1);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}
export function facadeTextures(materials, { bays, floors, seed }) {
  const bw = 84;
  const fh = 116;
  const w = bays * bw;
  const h = floors * fh;
  const lit = [];
  const map = materials.createCanvasTexture(w, h, (ctx) => {
    const rng = createRng(seed);
    ctx.fillStyle = "#e9e6dd";
    ctx.fillRect(0, 0, w, h);
    // Weather mottling
    for (let i = 0; i < 900; i++) {
      ctx.fillStyle = `rgba(${120 + rng() * 60}, ${115 + rng() * 55}, ${100 + rng() * 50}, ${0.02 + rng() * 0.04})`;
      ctx.fillRect(rng() * w, rng() * h, 6 + rng() * 40, 3 + rng() * 22);
    }
    for (let f = 0; f < floors; f++) {
      const y0 = f * fh;
      // Floor slab line and a painted dado
      ctx.fillStyle = "#b9b5aa";
      ctx.fillRect(0, y0, w, 7);
      ctx.fillStyle = "#d9d5ca";
      ctx.fillRect(0, y0 + fh - 30, w, 30);
      for (let b = 0; b < bays; b++) {
        const x0 = b * bw;
        // Door
        ctx.fillStyle = "#7a5a3c";
        ctx.fillRect(x0 + 8, y0 + 34, 24, fh - 34);
        ctx.fillStyle = "#5e4530";
        ctx.fillRect(x0 + 8, y0 + 34, 24, 3);
        ctx.fillStyle = "#c9c2a8";
        ctx.fillRect(x0 + 27, y0 + 78, 3, 5);
        // Vent above the door
        ctx.fillStyle = "#3d4a52";
        ctx.fillRect(x0 + 8, y0 + 18, 24, 12);
        // Window with louvres
        const isLit = rng() < 0.42;
        lit.push([x0 + 40, y0 + 34, 36, 44, isLit, rng()]);
        ctx.fillStyle = "#31404b";
        ctx.fillRect(x0 + 40, y0 + 34, 36, 44);
        ctx.fillStyle = "rgba(140, 170, 190, 0.35)";
        for (let l = 0; l < 6; l++) ctx.fillRect(x0 + 41, y0 + 36 + l * 7, 34, 2);
        ctx.strokeStyle = "#f2f0ea";
        ctx.lineWidth = 2;
        ctx.strokeRect(x0 + 40, y0 + 34, 36, 44);
        ctx.beginPath();
        ctx.moveTo(x0 + 58, y0 + 34);
        ctx.lineTo(x0 + 58, y0 + 78);
        ctx.stroke();
        if (rng() < 0.3) {
          // Curtain
          ctx.fillStyle = [
            "rgba(200,120,90,0.7)",
            "rgba(110,140,190,0.7)",
            "rgba(220,210,170,0.7)",
            "rgba(120,170,130,0.7)",
          ][Math.floor(rng() * 4)];
          ctx.fillRect(x0 + 42, y0 + 36, 15, 40);
        }
        // Room number plate
        ctx.fillStyle = "#12365f";
        ctx.fillRect(x0 + 13, y0 + 40, 12, 6);
        // Rain streak under the window
        if (rng() < 0.5) {
          const g = ctx.createLinearGradient(0, y0 + 78, 0, y0 + fh);
          g.addColorStop(0, "rgba(90,88,78,0.22)");
          g.addColorStop(1, "rgba(90,88,78,0)");
          ctx.fillStyle = g;
          ctx.fillRect(x0 + 44 + rng() * 20, y0 + 78, 5 + rng() * 6, fh - 78);
        }
      }
    }
  });
  const emissiveMap = materials.createCanvasTexture(w, h, (ctx) => {
    ctx.fillStyle = "#000000";
    ctx.fillRect(0, 0, w, h);
    for (const [x, y, ww, hh, isLit, r] of lit) {
      if (!isLit) continue;
      ctx.fillStyle = r < 0.7 ? "#ffd9a0" : r < 0.9 ? "#fff3dc" : "#bcd8ff";
      ctx.globalAlpha = 0.65 + r * 0.35;
      ctx.fillRect(x, y, ww, hh);
      ctx.globalAlpha = 1;
    }
  });
  return { map, emissiveMap };
}

export function clayRoofTexture(materials) {
  const tex = materials.createCanvasTexture(256, 256, (ctx, w, h) => {
    const rng = createRng(4242);
    ctx.fillStyle = "#b5532a";
    ctx.fillRect(0, 0, w, h);
    const rows = 8;
    const cols = 8;
    const rh = h / rows;
    const cw = w / cols;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const tone = 150 + rng() * 60;
        ctx.fillStyle = `rgb(${tone + 25}, ${tone * 0.48}, ${tone * 0.26})`;
        ctx.fillRect(c * cw + 1, r * rh, cw - 2, rh - 2);
        const g = ctx.createLinearGradient(c * cw, 0, (c + 1) * cw, 0);
        g.addColorStop(0, "rgba(0,0,0,0.25)");
        g.addColorStop(0.5, "rgba(255,220,180,0.14)");
        g.addColorStop(1, "rgba(0,0,0,0.25)");
        ctx.fillStyle = g;
        ctx.fillRect(c * cw, r * rh, cw, rh);
      }
      ctx.fillStyle = "rgba(40, 18, 8, 0.5)";
      ctx.fillRect(0, (r + 1) * rh - 3, w, 3);
    }
    for (let i = 0; i < 40; i++) {
      ctx.fillStyle = `rgba(40, 46, 30, ${0.08 + rng() * 0.12})`;
      ctx.fillRect(rng() * w, rng() * h, 10 + rng() * 40, 6 + rng() * 20);
    }
  });
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(1 / 2.2, 1 / 2.4);
  return tex;
}

export function rosterWallTexture(materials) {
  const tex = materials.createCanvasTexture(512, 256, (ctx, w, h) => {
    const rng = createRng(77);
    ctx.fillStyle = "#e3b93c";
    ctx.fillRect(0, 0, w, h);
    for (let i = 0; i < 500; i++) {
      ctx.fillStyle = `rgba(${120 + rng() * 60}, ${90 + rng() * 40}, ${30 + rng() * 30}, ${0.03 + rng() * 0.05})`;
      ctx.fillRect(rng() * w, rng() * h, 8 + rng() * 50, 4 + rng() * 30);
    }
    // Capping and plinth
    ctx.fillStyle = "#8f2f22";
    ctx.fillRect(0, 0, w, 16);
    ctx.fillStyle = "#6f6a60";
    ctx.fillRect(0, h - 30, w, 30);
    // Band of red terracotta roster (ventilation) blocks
    const size = 32;
    for (let x = 0; x < w; x += size) {
      for (let y = 40; y < 40 + size * 2; y += size) {
        ctx.fillStyle = "#a8402a";
        ctx.fillRect(x + 1, y + 1, size - 2, size - 2);
        ctx.fillStyle = "#3a1c14";
        ctx.beginPath();
        ctx.moveTo(x + size / 2, y + 5);
        ctx.lineTo(x + size - 5, y + size / 2);
        ctx.lineTo(x + size / 2, y + size - 5);
        ctx.lineTo(x + 5, y + size / 2);
        ctx.closePath();
        ctx.fill();
        ctx.fillStyle = "#a8402a";
        ctx.fillRect(x + size / 2 - 2, y + 5, 4, size - 10);
        ctx.fillRect(x + 5, y + size / 2 - 2, size - 10, 4);
      }
    }
    // Damp rising from the ground
    const g = ctx.createLinearGradient(0, h - 90, 0, h - 30);
    g.addColorStop(0, "rgba(70,80,50,0)");
    g.addColorStop(1, "rgba(70,80,50,0.35)");
    ctx.fillStyle = g;
    ctx.fillRect(0, h - 90, w, 60);
  });
  tex.wrapS = THREE.RepeatWrapping;
  tex.repeat.set(1 / 3.2, 1 / 2.3);
  return tex;
}

export function asphaltTexture(materials, dashed) {
  const tex = materials.createCanvasTexture(256, 256, (ctx, w, h) => {
    const rng = createRng(dashed ? 5 : 6);
    ctx.fillStyle = "#3d4043";
    ctx.fillRect(0, 0, w, h);
    for (let i = 0; i < 5000; i++) {
      const t = 40 + rng() * 60;
      ctx.fillStyle = `rgba(${t}, ${t}, ${t + 3}, 0.5)`;
      ctx.fillRect(rng() * w, rng() * h, 1.5, 1.5);
    }
    for (let i = 0; i < 14; i++) {
      ctx.fillStyle = `rgba(25, 26, 28, ${0.1 + rng() * 0.14})`;
      ctx.fillRect(rng() * w, 0, 10 + rng() * 26, h);
    }
    if (dashed) {
      ctx.fillStyle = "rgba(235, 232, 220, 0.85)";
      ctx.fillRect(w / 2 - 3, 20, 6, h * 0.5);
    }
  });
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  return tex;
}

export function signBoardTexture(materials, office) {
  return materials.createCanvasTexture(448, office ? 296 : 154, (ctx, w, h) => {
    ctx.fillStyle = "#07866d";
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = ctx.fillStyle = "#fff";
    ctx.lineWidth = 6;
    ctx.strokeRect(5, 5, w - 10, h - 10);
    ctx.font = "bold 44px Arial";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    if (!office) {
      ctx.font = "bold 80px Arial";
      ctx.fillText("Gedung F", w / 2, h / 2);
      return;
    }
    ctx.fillRect(5, 101, w - 10, 6);
    ctx.fillText("Gedung A, D", w * 0.42, 55);
    ctx.fillText("Kantor Asrama", w * 0.59, 161);
    ctx.fillText("Gedung A, D, F", w * 0.59, 227);
    for (const [x, y, angle] of [
      [393, 54, 0],
      [54, 197, -Math.PI / 2],
    ]) {
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(angle);
      ctx.fillRect(-9, -10, 18, 42);
      ctx.beginPath();
      ctx.moveTo(-28, -4);
      ctx.lineTo(0, -34);
      ctx.lineTo(28, -4);
      ctx.fill();
      ctx.restore();
    }
  });
}
