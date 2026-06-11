const { app, BrowserWindow } = require("electron");
const path = require("path");
const fs = require("fs");
const http = require("http");
const { spawn } = require("child_process");

if (process.env.ELECTRON_RELOAD === "1") {
    require("electron-reloader")(module, {
        watchRenderer: true,
        ignore: [/node_modules|backend\\outputs|backend\\uploads/],
    });
}

let backendProcess = null;

function resolvePythonPath() {
    const backendDir = path.join(__dirname, "..", "backend");
    const windowsVenv = path.join(backendDir, "venv", "Scripts", "python.exe");
    const unixVenv = path.join(backendDir, "venv", "bin", "python");

    if (fs.existsSync(windowsVenv)) return windowsVenv;
    if (fs.existsSync(unixVenv)) return unixVenv;
    return "python";
}

function isBackendHealthy() {
    return new Promise((resolve) => {
        const req = http.get("http://localhost:5000/status", (res) => {
            res.resume();
            resolve(res.statusCode === 200);
        });
        req.on("error", () => resolve(false));
        req.setTimeout(800, () => {
            req.destroy();
            resolve(false);
        });
    });
}

function startBackend() {
    if (backendProcess) return;

    const backendDir = path.join(__dirname, "..", "backend");
    const pythonPath = resolvePythonPath();

    backendProcess = spawn(pythonPath, ["app.py"], {
        cwd: backendDir,
        env: { ...process.env, PYTHONUNBUFFERED: "1", PYTHONIOENCODING: "utf8" },
        stdio: "pipe",
    });

    backendProcess.stdout.on("data", (data) => {
        process.stdout.write(`[backend] ${data}`);
    });

    backendProcess.stderr.on("data", (data) => {
        process.stderr.write(`[backend] ${data}`);
    });

    backendProcess.on("close", () => {
        backendProcess = null;
    });
}

function stopBackend() {
    if (!backendProcess) return;
    if (process.platform === "win32") {
        spawn("taskkill", ["/pid", backendProcess.pid, "/f", "/t"]);
    } else {
        backendProcess.kill();
    }
    backendProcess = null;
}

async function waitForBackendReady() {
    const maxAttempts = 40;
    for (let i = 0; i < maxAttempts; i += 1) {
        if (await isBackendHealthy()) return true;
        await new Promise((resolve) => setTimeout(resolve, 500));
    }
    return false;
}

function createWindow() {
    const win = new BrowserWindow({
        width: 1280,
        height: 800,
        minWidth: 1024,
        minHeight: 700,
        backgroundColor: "#f7f3ed",
        webPreferences: {
            preload: path.join(__dirname, "preload.js"),
            contextIsolation: true,
        },
    });

    win.loadURL("http://localhost:5000");
}

app.whenReady().then(async () => {
    const alreadyRunning = await isBackendHealthy();
    if (!alreadyRunning) {
        startBackend();
        await waitForBackendReady();
    }

    createWindow();

    app.on("activate", () => {
        if (BrowserWindow.getAllWindows().length === 0) createWindow();
    });
});

app.on("before-quit", () => {
    stopBackend();
});

app.on("window-all-closed", () => {
    if (process.platform !== "darwin") {
        app.quit();
    }
});
