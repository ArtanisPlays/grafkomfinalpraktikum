# Aula Asrama ITS

Explore the communal hall, canteen and nearby dormitory grounds in Surabaya. Three.js loads the finished Aula, people and tree exports from `public/models/`. JavaScript builds the exterior around their existing layout at one metre per world unit.

![Aula seen from the court](docs/screenshots/default.jpg)

## Run locally

Use a WebGL 2 browser and a Node version supported by Vite 8. The build was tested with Node 24. Run these commands from the repository root.

```sh
npm ci
npm run dev
```

Open the address printed by Vite, usually [localhost:5173](http://localhost:5173/). All six exported models are included. Running the viewer requires no Blender steps.

```sh
node --test tests/site.test.js
npm run build
npm run preview
```

## Explore

| Action | Controls |
| --- | --- |
| Orbit, pan, zoom | Drag, right-drag and scroll. On touchscreens drag with one finger, pan or pinch with two. |
| Select view | Kamera or keys 1 to 9 and 0. Press R in orbit mode to return to the overview. |
| Walk | Jalan or F. Move with WASD or up and down. Hold Shift to run. Use the touch pad on a phone. |
| Look and adjust height | Move the mouse when captured, drag or turn with left and right. Alt with up or down tilts the view. E raises the camera and Q lowers it. |
| Leave walk mode | F or Escape |
| Change time | Select the clock. N switches between afternoon and night. |
| Change quality, show people or statistics | Tampilan. P toggles people while orbiting. |
| Help, fullscreen, hide controls | Top corner buttons. Use ? for help and H or the eye button to restore the interface. |

## Edit the environment

Start with [site layout](src/scene/site/layout.js) for positions and dimensions. The [site report](docs/site.md) includes the evidence, uncertainty, component guide, feature inventory, performance comparison and screenshots. The [Blender documentation](docs/README.md) describes the source assets separately.
