/**
 * Pembagian paket model Blender (lihat docs/README.md, bagian Pembagian Paket).
 *
 * Satu sumber aturan untuk dua pemakai:
 *  - blender/scripts/common/dump_procedural.mjs, yang memilih mesh prosedural untuk
 *    dibangun ulang di Blender per paket;
 *  - models.js, yang menyembunyikan mesh prosedural yang sudah digantikan .glb.
 *
 * Zona: WA (paket 1, cangkang Wing A), WB (paket 2, Wing B + tangga + mezanin),
 * KD (paket 3, kedai), MP (paket 4, mebel dan properti), KEEP (tetap prosedural).
 */

const XB = 11.6; // batas Wing A / Wing B untuk grup yang ada di kedua sayap

/** names: nama grup dari akar sampai mesh (lihat pathOf), c: pusat bbox dunia [x, y, z]. */
export function zoneOf(names, c, tag = {}) {
  const has = (n) => names.includes(n);
  const [x, y, z] = c;
  // building.js
  if (has("FloorAndPlinth")) return x < 11.5 ? "WA" : "WB";
  if (has("StructuralColumns")) return x > 12 || z < -2 ? "WB" : "WA";
  if (has("MainHallStructure") || has("OfficeRoom")) return "WA";
  if (has("MezzanineAndNorthWall")) return tag.northWallA ? "WA" : "WB";
  if (has("CurvedStaircase") || has("SteelWingStructure")) return "WB";
  if (has("LampsAndFixtures")) return x < XB ? "WA" : "WB";
  // details.js
  if (has("SleepingCat")) return "KEEP";
  if (has("RoofTrim") || has("Electrical") || has("Signage")) return x < XB ? "WA" : "WB";
  if (has("SkylightDetails") || has("OfficeDetails")) return "WA";
  if (has("StairwellDetails") || has("MezzanineDeck") || has("SteelWingExtras")) return "WB";
  if (has("WashCorner")) return "KD";
  if (has("SurfaceWear")) {
    if (y > 3.0 && z > -2.0 && z < -1.5 && x < XB) return "WB"; // rembesan di parapet/tepi mezanin
    return x < XB ? "WA" : "WB";
  }
  // furniture.js
  if (has("red-divider-wall") || has("office-interior-furniture")) return "WA";
  if (has("steel-picnic-tables") || has("wing-b-white-counter")) return "WB";
  if (has("canteen-bench-tables") || has("lesehan-tables")) return "MP";
  // stalls.js, stallClutter.js
  if (has("FoodStalls") || has("StallClutter")) return "KD";
  // props.js
  if (has("WallFan") || has("FireExtinguisher")) return "WB";
  if (has("PropsAndSignage")) return "MP";
  return "KEEP";
}

/** Nama grup (dan tag) dari akar sampai objek. */
export function pathOf(o) {
  const names = [];
  for (let p = o; p; p = p.parent) {
    if (p.name) names.unshift(p.name);
    if (p.userData?.tag) names.unshift(p.userData.tag);
  }
  return names;
}

/**
 * Beri nama dan tag yang dibutuhkan zoneOf pada hasil builder prosedural:
 * kipas dinding dan APAR (dicocokkan dengan posisi di spec), kepala dan rotor kipas,
 * bagian dinding utara Wing A di grup mezanin, dan engsel panel plafon yang lepas.
 * roots: { building, props, details } hasil createBuilding, createProps, createDetails.
 */
export function tagProcedural({ building, props, details }, spec) {
  if (props) {
    const near = (o, p) => Math.hypot(o.position.x - p.x, o.position.y - p.y, o.position.z - p.z) < 1e-6;
    props.children.forEach((ch) => {
      spec.props.wallFans.forEach((f, i) => {
        if (near(ch, f)) ch.name = `WallFan_${i + 1}`;
      });
      spec.props.fireExtinguishers.forEach((f, i) => {
        if (near(ch, f)) ch.name = `FireExtinguisher_${i + 1}`;
      });
    });
    for (const ch of props.children) {
      const tag = ch.name.startsWith("WallFan_") ? "WallFan" : ch.name.startsWith("FireExtinguisher_") ? "FireExtinguisher" : null;
      if (!tag) continue;
      ch.userData.tag = tag;
      if (tag === "WallFan") {
        // kepala (dinamis) berisi rotor: grup tanpa nama yang berisi bilah
        const head = ch.children.find((o) => o.userData.dynamic);
        head.name = `${ch.name}_head`;
        const rotor = head.children.find((o) => o.isGroup);
        rotor.name = `${ch.name}_rotor`;
        rotor.userData.dynamic = true;
      }
    }
  }
  if (building) {
    // anak ke-0 (dinding utara Wing A) dan ke-2 (plint hitam) termasuk cangkang Wing A;
    // sisanya (pintu lantai 2, pelat, parapet, baki kabel) milik mezanin
    const mz = building.children.find((g) => g.name === "MezzanineAndNorthWall");
    mz.children[0].userData.northWallA = true;
    mz.children[2].userData.northWallA = true;
  }
  if (details) {
    const sky = details.children.find((g) => g.name === "SkylightDetails");
    const hinge = sky.children.find((o) => o.userData.dynamic);
    hinge.name = "SkylightHangingPanel";
  }
}
