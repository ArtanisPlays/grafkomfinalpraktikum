# Aula Asrama ITS

Explore the communal hall, canteen and nearby dormitory grounds in Surabaya. Three.js loads the finished Aula, people and tree exports from `public/models/`. JavaScript builds the exterior around their existing layout at one metre per world unit.

![Aula seen from the court](public/aula-preview.jpg)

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

## Desktop app

After `npm ci`, run `npm run desktop` to build the viewer and launch it in Electron. The first run downloads Electron. The packaged app includes the models, textures and fonts and runs offline without Node or a web server. It needs WebGL 2.

On Linux, Electron selects the display backend automatically. To choose one explicitly, run either command below. The same flags work on the packaged executable.

```sh
npm run desktop -- --ozone-platform=wayland
npm run desktop -- --ozone-platform=x11
```

The second command uses XWayland in a Wayland session with XWayland installed, or X11 in an X session.

Run `npm run desktop:test` on a graphical desktop to check that the WebGL scene loads. Run `npm run desktop:package` to build for the current OS and CPU. Find the output in `release/`.

| Platform | Package |
| --- | --- |
| Windows | NSIS installer (`.exe`) |
| macOS | Disk image (`.dmg`) |
| Linux | AppImage and `.tar.gz`. Make the AppImage executable or extract the archive and run `./aula-asrama-its`. |

The manual [Desktop builds workflow](.github/workflows/desktop.yml) produces x64 packages for all three platforms and an arm64 package for Apple silicon. Download the artifacts from the workflow run. These builds lack publisher signing and macOS notarization, so Windows or macOS may warn or block launch.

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

## Embedding the tour

Use the homepage URL in Canva's Embed app. [Canva uses Iframely](https://www.canva.dev/docs/apps/embedding-rich-media/), so interactive playback requires [provider approval](https://iframely.com/qa/request). For a custom domain, set `VITE_SITE_URL` to the HTTPS origin without a trailing slash and rebuild before submitting. Until approved, link the [preview image](public/aula-preview.jpg) to the homepage in Canva.

For sites that accept HTML, the embed view starts with controls hidden. Press H or select the eye button to restore them.

```html
<iframe title="Aula Asrama ITS"
  src="https://grafkomfinalpraktikum.vercel.app/?embed=1"
  style="width:100%;aspect-ratio:16/10;border:0"
  loading="lazy" allowfullscreen></iframe>
```
