const { app, BrowserWindow, Menu, net, protocol } = require("electron");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

// Give Vite's root-relative assets and Three.js fetches a shared offline origin.
protocol.registerSchemesAsPrivileged([
  { scheme: "aula", privileges: { standard: true, secure: true, supportFetchAPI: true } },
]);

function serveAsset(request) {
  const { host, pathname } = new URL(request.url);
  // Only admit plain path segments from the build, including on Windows.
  if (host !== "viewer" || !/^\/(?:[\w-]+\/)*[\w-][\w.-]*$/.test(pathname)) {
    return new Response(null, { status: 404 });
  }
  const file = path.join(__dirname, "..", "dist", pathname);
  return net.fetch(pathToFileURL(file).href);
}

function createWindow() {
  const window = new BrowserWindow({
    width: 1280,
    height: 800,
    backgroundColor: "#126258",
    icon: path.join(__dirname, "icon.png"),
    webPreferences: { sandbox: true, contextIsolation: true, nodeIntegration: false },
  });
  window.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  window.webContents.on("will-navigate", (event) => event.preventDefault());
  window.loadURL("aula://viewer/index.html");
}

app.whenReady().then(() => {
  protocol.handle("aula", serveAsset);
  if (process.platform !== "darwin") Menu.setApplicationMenu(null);
  createWindow();
  app.on("activate", () => {
    if (!BrowserWindow.getAllWindows().length) createWindow();
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
