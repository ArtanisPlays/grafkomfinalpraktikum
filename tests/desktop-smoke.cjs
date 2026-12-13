const { app } = require("electron");

app.once("browser-window-created", (_, window) => {
  const contents = window.webContents;
  contents.on("console-message", ({ message }) => console.log(message));
  contents.once("did-finish-load", async () => {
    const ready = await contents.executeJavaScript(`
      new Promise(resolve => {
        const timer = setInterval(() => {
          const loading = document.querySelector("#loading");
          if (loading && loading.querySelector("button").hidden) return;
          clearInterval(timer);
          resolve(!loading && !!document.querySelector("canvas")?.getContext("webgl2"));
        }, 250);
      })
    `);
    console.log(ready ? "WebGL scene ready" : "Scene failed to load");
    app.exit(ready ? 0 : 1);
  });
});
setTimeout(() => {
  console.error("Timed out waiting for the viewer");
  app.exit(1);
}, 90000);

// Optionally exercise the packaged main process and assets from an app.asar.
const archive = process.argv.find((arg) => arg.endsWith(".asar"));
require(archive ? require("node:path").resolve(archive, "desktop/main.cjs") : "../desktop/main.cjs");
