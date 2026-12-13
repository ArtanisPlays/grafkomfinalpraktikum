# Aula Asrama ITS site reconstruction

## Evidence and alignment

The [shared Drive folder](https://drive.google.com/drive/folders/1FfcZFLE_gzrXseOG5Ne814vjuMgrRKTh) contained 102 JPEGs and three MP4s. I reviewed the photographs in contact sheets, enlarged exterior details and inspected frames across each video. The references remain outside the repository.

| Reference | What it establishes |
| --- | --- |
| 11 November 2026, IMG20261111153637 through 153655, 153734 and 153736 | Dark interlocking walkway, cuts through raised lawn, ornamental trees, separate green and yellow bins, stone edge, road and trees beyond |
| IMG_20261111_153045 through 153152, 154451, 154507 and 154532 | Steel wing corner, hexagonal court, sorted bins, low roof over cars, scooters, tree and two-storey cream façade with clay tiles. The yellow wall has a red perforated band. |
| IMG_20261111_153221 through 153533, 153737 and 153740 | Vehicle orientation beside the stair, the path along the hall and direction boards. The larger sign points straight to A and D and left to the office and A, D and F. |
| IMG_20261111_154721 | Narrow drain, planting strip, blue bicycle shelter and mesh fence behind the office |
| VID20261111153346, 0 to 6.2 s, 2 frames/s | Mezzanine pan. The open side, garden and bin group become particularly clear after 4 s. |
| VID20261111153403, 0 to 6.4 s, 2 frames/s | Looking down the stairs, the pickup and cart emerge around 2 s. The last frames relate the pickup bed to the bins and the garden crossing. |
| VID_20261111_154134, 0 to 16.6 s, 1 frame/s | Rectangular interlocking blocks, tire and plinth in close-up. The cat belongs to the existing inventory. |
| Other November interior images and five 1 December WhatsApp images | Cross-checks of the office, stalls, tables, signboards, lighting, floor and ceiling. The December views add little exterior coverage. |

[Google Maps](https://maps.app.goo.gl/LhFBtYcTHHuyHdaA8) locates the Aula near 7.288075 S, 112.792103 E. The north-up, untilted satellite view shows the long axis almost north-south, a small west pond and Danau Asrama on the east. I matched the open edge, offset steel wing, clay-roofed blocks and covered links. The [ITS guide, page 4](https://asrama.its.ac.id/docs/flyer-asrama-2026.pdf#page=4) groups the office and Aula at F. Its pictograms establish block identities and connectivity. The [ITS accommodation page](https://asrama.its.ac.id/index.php/dashboard) corroborates the campus and facilities.

The export axes and all six GLB files are unchanged. One unit is one metre. The old local drawing labels in layoutSpec.js use east for +X and south for +Z. On the map +X points approximately north and +Z points east toward the lake. The lighting follows that geographic interpretation. The [original repository](https://github.com/ArtanisPlays/grafkomfinalpraktikum) and local revision df03c5c supplied the technical baseline.

## Measurements

I used Google Maps Measure distance between visible endpoints in the same view, checked against its 10 m bar of approximately 68 pixels. I used the wider 20 m bar of approximately 68 pixels for peripheral placement. Uncertainties below are practical bounds for picking roof edges, vegetation cover, parallax and fitting the existing asset. They are estimates, not survey statistics.

| Feature | Evidence and method | Implemented size or placement | Estimated uncertainty |
| --- | --- | --- | --- |
| Aula | Existing layout and exports | Wing A 25.5 × 15 m, Wing B 10 × 18 m, floor 0, grade −0.25 m | Fixed model |
| Long eave | Maps roof span about 30 m | Keep model footprint. Roof endpoints include overhangs and differ from the interior span. | 1 to 2 m on aerial reading |
| Lake | Eave to visible bank about 21 m | z near 30 m, about 21.5 m from open floor edge | 2 to 4 m |
| Paved court toward D | Roof to roof about 17.5 m | Main court x 23 to 40 m | 2 m |
| Block D | Roof length about 58.5 m | 57 m walls plus 1.2 m total roof extension | 2 m |
| West shelter | Roof length 33 m, depth estimated by scale bar | 33 × 9 m | 1 to 2 m |
| Covered link to C | Roof break about 16.4 m | 17 × 3 m | 1 to 2 m |
| South cross street and approach | Widths about 6.7 and 10.4 m | 6.6 and 10 m | 1 m |
| Other blocks and streets | Wider satellite image and guide | 56 to 61 m dorm bars, 5 to 6 m local streets, 12 m outer road | 3 to 8 m on footprints and offsets, 1 to 3 m on widths |
| Front garden | 5 m column spacing and 0.5 m floor grid compared with photos and stair pan | 1.1 m inner strip, 4.4 m planting depth, 3 m outer lane, roughly 1.2 m cuts | 0.3 to 1.5 m |
| Levels and drainage | Plinth, bin wheels and visible curb heights | Beds 0.09 m above paving, bank 0.35 m higher, 0.38 m drain, water level −0.78 m | 0.05 to 0.2 m on edges, at least 0.5 m on water |
| Landscaping | Crown positions from overhead imagery and plant heights relative to people and beams | 2 to 3.5 m ornamentals, mature trees 7 to 15 m | 1 to 5 m on position, 25 to 40 percent on height |
| Dorm height and vehicles | Balcony levels, doors and stair photos | 3.35 m storeys, 4.25 m vehicle lengths, 2.55 m shelter eaves | 0.3 to 0.7 m for nearby elements |

## Limits

- The Maps place gallery included an April 2022 night photograph by Deny Project showing the corrugated shelter and its green supports. The Street View layer showed coverage on Jalan Teknik Elektro but returned no usable panorama at the attempted road point. No Street View dimensions were inferred. The satellite scene has no verified capture date.
- The office is already in Wing A. The long adjoining roof is ambiguous where it meets F. Only the separate northern corridor volume is represented. The photographed parking and gable relationships do not all match the fixed wing openings exactly. No wall, eave, stair, floor or fixture was altered to compensate.
- The dorm façades, pitch, tree species and individual canopy boundaries, pond profile, smaller paths and drain depth are approximations. Distant blocks are exterior masses. The scope ends around the nearest groups. Off-site streets, remote dorms and the full entrance complex are incomplete.
- The vehicles represent the photographed visit. Counts of partly obscured bikes and scooters are approximate. The larger sign and the smaller F marker are visible from inside the hall. The map alone cannot establish utility routes, so no overhead cables or speculative gate were added.
- Walking has water, trunk, vehicle and building checks. The eye-height controls still allow deliberate elevation changes. There is no full physics simulation of every furnishing, fence, wall or stair. The character routes are authored loops.

## Asset and code audit

The inventory below counts the node, mesh, material and image arrays in the actual GLB JSON. A mesh may contain several primitives and be used by several nodes.

| Export | Nodes | Meshes | Materials | Images | Existing content reused |
| --- | ---: | ---: | ---: | ---: | --- |
| wing-a.glb | 79 | 78 | 77 | 42 | Hall shell, office, ceiling and divider |
| wing-b.glb | 85 | 83 | 79 | 35 | Steel pavilion, stairs, mezzanine, fans and picnic seating |
| kedai.glb | 104 | 104 | 104 | 17 | Food stalls, fittings, wash area and equipment |
| mebel-properti.glb | 35 | 16 | 44 | 26 | Low tables, benches, props, indoor plants, signs and cat |
| orang.glb | 496 | 64 | 64 | 35 | Eight character rigs. The scene uses 29 figures including three walkers. |
| pohon.glb | 6 | 4 | 3 | 6 | Near and distant canopy, branches and trunk |

The old boot path generated and discarded 793 Wing A, 806 Wing B, 503 stall and 384 furniture meshes. The default viewer loads all four packages directly and keeps the existing loader conventions, including runtime batching, night lighting and six animated parts. Missing Aula files now produce a named error and retry action. Only explicit developer comparison switches import the pre-existing procedural builders. No new Aula geometry was authored.

The generic dorm ring, gate and overlapping road and lawn rectangles were removed. The outdoor bins, wind, bird animation, material utilities, sky, character poses and controls were reused or adapted. The site adds the two water outlines, stepped banks, drainage, tree wells, paving, links, shelters, façades, fence, directional signs, lamp, pickup, cart, cars, scooters and bicycles. The office, canteen and existing indoor planting are left to the exports.

### Where to make changes

| Module under src | Purpose |
| --- | --- |
| [scene/site/layout.js](../src/scene/site/layout.js) | Metre coordinates, footprints, routes, surface boundaries, planted groups and vehicle positions |
| [scene/site/terrain.js](../src/scene/site/terrain.js) | Surface construction, water, roads, beds, edges and ground height lookup |
| [scene/site/textures.js](../src/scene/site/textures.js) | Shared generated surface textures, metric mapping and material variation |
| [scene/site/buildings.js](../src/scene/site/buildings.js) | Configurable dormitory exteriors and shelters |
| [scene/site/vehicles.js](../src/scene/site/vehicles.js) | Four and two wheeled vehicles and cart |
| [scene/site/plants.js](../src/scene/site/plants.js) and [scene/pohonModel.js](../src/scene/pohonModel.js) | Low planting, wind, tree heights, near and distant models and instancing |
| [scene/outdoor.js](../src/scene/outdoor.js) | Bins, signs and lighting |
| [scene/surroundings.js](../src/scene/surroundings.js) and [scene/optimize.js](../src/scene/optimize.js) | Environment assembly and batching by material within each group |
| [main.js](../src/main.js) and [ui.js](../src/ui.js) | Loading, navigation, render loop, responsive toolbar, panels, keyboard and touch |

Change individual components in the layout or factories before batching. In a raycast hit on a merged exterior mesh, look up the entry in `hit.object.userData.parts` where `start <= hit.faceIndex < end`. Its `path` identifies the source group. For instanced trees use the sector name and `hit.instanceId`. The first 11 bank trees switch between the export's two detail levels at 28 m. Other groups use the distant meshes and shared materials.

## Feature inventory

| Original capability | Current access and changes |
| --- | --- |
| Orbit with damping, pan, zoom | Left drag, right drag, wheel, one finger orbit and two finger pan or pinch. Added zoom buttons and portrait field of view adjustment. |
| Camera transitions, reset | Kamera, 1 to 8 and R. Retained Gambaran umum, Area lesehan, Kedai, Meja baja, Tangga dan kantor, Tepi luar, Mezanin and Jalan taman. The overview looks across the court. Added 9 for Tampak udara and 0 for Tepi danau. The old README mentioned a ninth cat view, but the actual app contained eight presets. |
| Walk, terrain following and head movement | Jalan or F, WASD, up and down, Shift to run, E and Q for height. Pointer lock or drag to look, left and right to turn, Alt with up or down to pitch. Exit with F or Escape. The added touch pad supports simultaneous looking and walking. |
| Time and lighting | Clock panel from 05:30 to 21:00 in three minute steps. Five shortcuts at 07:00, 12:00, 15:30, 17:27 and 19:30. N switches between 15:30 and 19:30. The new 09:00 opening shows the garden and façade in morning light. |
| Atmosphere and animation | Retained photo and procedural skies, fog, sun and moon, environment lighting, night lamps, wind, birds, fans, ceiling panel, cat and people. There were no independent weather, wind or animation switches. |
| Visibility | P in orbit mode or the people switch in Tampilan. The outdoor walk follows the paved garden edge. |
| Rendering | Tampilan offers Auto and the original Ultra, Tinggi, Sedang and Rendah tiers. Auto starts on High and can step down below 21 fps. Selecting a fixed tier overrides it. Shadows remain available in each tier. |
| Effects | Ultra and High use HDR, MSAA, ambient occlusion, bloom and floor reflections. Medium omits ambient occlusion. Low renders directly. The mirror skips the exterior layer and switches off above 28 m. |
| Diagnostics | Tampilan can reveal frame rate, quality, calls and triangles. See below for the console API. |
| Loading and responsive controls | Progress labels and retry. One panel at a time, outside click or Escape to dismiss. Help with ?, fullscreen where supported, H to hide or restore, eye button to restore on touchscreens. |

The console entry point remains `window.__SCENE_DEBUG__`. It exposes `scene`, `camera`, `controls`, `renderer`, `atmosphere`, `pipeline`, `materials`, `mergeStats`, `blenderStats`, `fps`, `frameInfo`, `presetCount`, `goToPreset` (zero based), `setTime`, `setQuality`, `setPeopleVisible`, `enterWalk`, `exitWalk` and `renderFrame`. The normal material helper object only needs canvas textures and night glow registration. The full legacy material library loads for comparison mode. Existing query switches include `?model=prosedural`, `?tanpa=WA,KD`, `?orang=prosedural`, `?pohon=prosedural` and `?langit=prosedural`.

## Render measurements

Playwright ran Chromium with SwiftShader software WebGL on the same host, using Vite at 1120 × 720 and device pixel ratio 1. Each run pinned the quality through the debug hook, collected 12 consecutive animation frame timestamps, and averaged the final eight intervals. Calls and triangles are from the final frame across passes. Resource counts come from Three.js renderer.info.memory and do not measure GPU bytes.

| Version | Tier | Frame ms | fps | Draw calls | Triangles | Geometries | Textures |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | High | 2,890 | 0.346 | 931 | 2,195,651 | 296 | 247 |
| Updated | High | 3,206 | 0.312 | 902 | 2,292,020 | 302 | 248 |
| Original | Low | 1,891 | 0.529 | 316 | 786,541 | 295 | 228 |
| Updated | Low | 1,962 | 0.510 | 327 | 912,080 | 301 | 229 |

Time from navigation to availability of the scene debug object was 1.97 s before and 2.60 s after in these runs. This precedes the first displayed frame. The samples use each version's own opening camera and time of day, so visibility, lighting and workload differ. These are short runs. The High tier saved 29 draw calls, but frame time rose about 11 percent on High and 4 percent on Low. Neither version ran at interactive speed on SwiftShader. Hardware GPU frame rates and physical phone performance remain unverified.

To limit the extra work, the site uses shared surface maps, per-group batching, tree instancing, reduced detail away from the garden, static sunlight shadows refreshed on time changes, depth rejection for sky pixels, and a shorter list of objects in the mirror and ambient occlusion passes. Auto quality now includes slow frames in the step-down decision. The normal boot path avoids allocating the old procedural hall. The new font is served locally through the Plus Jakarta Sans Fontsource package.

## Verification

- Compared the north-up render with the roof axes, paths, shelter, two ponds and approaches visible on the map. Reviewed the stair-side vehicle view, garden cuts, bin placements, masonry edge, rooflines and outward view against the supplied photographs and video frames. The screenshots use approximate viewpoints. The sun path approximates November lighting without exact solar or weather calibration.
- The three Node tests check the paving against both footprints and adjoining patches, tree bases against ponds and dorms, and the complete outdoor walking loop at intervals of at most 10 cm against paving, levels and obstacles.
- Chromium checks exercised model loading, preset selection, reset, orbit, pan, zoom, walk, height, running, time presets and slider endpoints, quality and auto selection, visibility, statistics, fullscreen, panel dismissal, shortcut focus handling and restoration of hidden controls. Tested panel bounds at 320 × 568, 390 × 844, 740 × 360, 1024 × 768 and 1366 × 768. Emulated touch checks covered pinch, taps, walking while turning and 844 × 390 landscape. Legacy procedural Aula comparison modes were retained by code review and excluded from the rendering tests.
- Normal runs reported no missing requests or JavaScript errors. Chromium logged GPU stalls during pixel readback. A separate intentional Wing B request failure showed the missing filename and retry control. Retry loaded all four packages after the block was lifted.
- The Vite production build passed with a size warning for the 860 kB minified main JavaScript bundle, about 234 kB gzipped. The separate legacy comparison chunk is about 97 kB minified.
- SHA-256 checks against the pre-work manifest matched all 64 files under `blender/`, including the existing untracked project configuration, and all six GLBs in `public/models/`. There were no tracked changes under either directory. No Blender, generation or export command ran.

### Export SHA-256 values

```text
fad462b0526a0337c49a58c364aad61faa9250dffd887983625681bee920e723  ./public/models/kedai.glb
97283a7f2d4c958967b6aad9a71151f0e62173d05a9f2217e5416467121fec32  ./public/models/mebel-properti.glb
ee77e473952dbfa34e8831a779c0ebc2cedcbcf1f4777d1c27523f2e388a52ef  ./public/models/orang.glb
6a39edd620b875be4e894eda47e59c372fa2681766fb0593e1accd589e307bfc  ./public/models/pohon.glb
4255ac9c297141d370265cf43b4264e085dfdc5105af265fa13e0aab2fecaecc  ./public/models/wing-a.glb
9d076befbfa0907c6cd4c1eb35b546baa2b0b19f5f17f37fd7210bfc9071fc25  ./public/models/wing-b.glb
```

## Screenshots

Captured from the running Three.js viewer on High at 1280 × 800, with a 390 × 844 mobile view. Open any image for its full resolution.

| Site | Ground views |
| --- | --- |
| [![Oblique aerial overview](screenshots/aerial.jpg)](screenshots/aerial.jpg) Aerial overview | [![Approach to the hall](screenshots/approach.jpg)](screenshots/approach.jpg) Main approach |
| [![Directly overhead, north up](screenshots/north.jpg)](screenshots/north.jpg) North up | [![Stair-side exterior and pickup](screenshots/exterior.jpg)](screenshots/exterior.jpg) Ground-level exterior |
| [![Path and neighboring dorm](screenshots/garden.jpg)](screenshots/garden.jpg) Garden and nearby dormitory | [![View from the open side of the hall](screenshots/outward.jpg)](screenshots/outward.jpg) Looking outward |

| Interface | Settings |
| --- | --- |
| [![Default viewer](../public/aula-preview.jpg)](../public/aula-preview.jpg) Default view | [![Expanded display panel](screenshots/display.jpg)](screenshots/display.jpg) Display settings |
| [![Night view](screenshots/night.jpg)](screenshots/night.jpg) Night lighting | [![Camera presets](screenshots/config.jpg)](screenshots/config.jpg) Camera selection |

[![Portrait view on mobile](screenshots/mobile.jpg)](screenshots/mobile.jpg)
