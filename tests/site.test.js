import assert from "node:assert/strict";
import test from "node:test";
import { LAYOUT_SPEC } from "../src/scene/layoutSpec.js";
import { site } from "../src/scene/site/layout.js";
import { containsXZ, exteriorHeight } from "../src/scene/site/terrain.js";

const inside = (x, z, [a, b, c, d]) => x >= a && x <= b && z >= c && z <= d;

test("paving meets the plinth without overlapping adjacent patches", () => {
  assert.equal(site.grade, LAYOUT_SPEC.exteriorGroundY);
  const wings = Object.values(LAYOUT_SPEC.wings).map((w) => [w.minX, w.maxX, w.minZ, w.maxZ]);
  for (const [i, [a, b, c, d]] of site.paving.entries()) {
    for (const [e, f, g, h] of [...wings, ...site.paving.slice(i + 1)]) {
      assert.ok(Math.max(a, e) >= Math.min(b, f) || Math.max(c, g) >= Math.min(d, h), "overlap at patch " + i);
    }
  }
  for (let x = -14; x < 11.5; x += 0.25) assert.ok(site.paving.some((r) => inside(x, 8.51, r)));
  for (let z = -14.5; z < 3.5; z += 0.25) assert.ok(site.paving.some((r) => inside(21.51, z, r)));
});

test("tree bases clear the ponds and buildings", () => {
  for (const [x, z] of [...site.trees, ...site.palms, ...site.ornamentals]) {
    assert.ok(!site.ponds.some((p) => containsXZ(p, x, z)), "trunk in pond at " + [x, z]);
    for (const b of site.buildings) {
      const [w, d] = b.yaw ? [b.depth, b.length] : [b.length, b.depth];
      assert.ok(Math.abs(x - b.x) > w / 2 || Math.abs(z - b.z) > d / 2, b.name);
    }
  }
});

test("outdoor walking loop stays on paving and clears obstacles including the closing turn", () => {
  const obstacles = [...site.trees, ...site.palms, ...site.ornamentals, ...site.lamps, ...site.signs, ...site.scooters];
  for (const [i, [x, z]] of site.walk.entries()) {
    const [u, v] = site.walk[(i + 1) % site.walk.length];
    const n = Math.ceil(Math.hypot(x - u, z - v) * 10);
    for (let j = 0; j <= n; j++) {
      const a = x + ((u - x) * j) / n,
        b = z + ((v - z) * j) / n;
      assert.ok(site.paving.some((r) => inside(a, b, r)));
      assert.equal(exteriorHeight(a, b), site.grade);
      assert.ok(obstacles.every(([tx, tz]) => Math.hypot(a - tx, b - tz) > 0.5));
      assert.ok(
        [site.pickup, site.cart, ...site.cars].every(([tx, tz]) => Math.abs(a - tx) > 1.2 || Math.abs(b - tz) > 2.5),
      );
    }
  }
});
