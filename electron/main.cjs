const { app, BrowserWindow, shell } = require('electron');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');

const APP_ROOT = path.resolve(__dirname, '..');
const HOST = '127.0.0.1';
const LINUX_KIOSK_SESSION = process.platform === 'linux' && process.env.APPLECY_KIOSK === '1';

if (process.platform === 'linux') {
  app.commandLine.appendSwitch('ozone-platform-hint', 'auto');
}

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.gif': 'image/gif',
  '.wasm': 'application/wasm',
  '.pk3': 'application/octet-stream',
  '.so': 'application/octet-stream',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.ico': 'image/x-icon'
};

let server;
let mainWindow;

function startLocalServer() {
  return new Promise((resolve, reject) => {
    server = http.createServer((req, res) => {
      if (req.method !== 'GET' && req.method !== 'HEAD') {
        res.writeHead(405, { Allow: 'GET, HEAD' });
        return res.end('Method Not Allowed');
      }

      let pathname;
      try {
        pathname = decodeURIComponent(new URL(req.url, `http://${HOST}`).pathname);
      } catch {
        res.writeHead(400);
        return res.end('Bad Request');
      }

      if (pathname === '/') pathname = '/index.html';
      const target = path.resolve(APP_ROOT, `.${pathname}`);
      const relative = path.relative(APP_ROOT, target);

      if (relative.startsWith('..') || path.isAbsolute(relative)) {
        res.writeHead(403);
        return res.end('Forbidden');
      }

      fs.stat(target, (statError, stat) => {
        if (statError || !stat.isFile()) {
          res.writeHead(404);
          return res.end('Not Found');
        }

        const headers = {
          'Content-Type': MIME_TYPES[path.extname(target).toLowerCase()] || 'application/octet-stream',
          'Content-Length': stat.size,
          'X-Content-Type-Options': 'nosniff',
          'Cache-Control': app.isPackaged ? 'public, max-age=3600' : 'no-store'
        };
        res.writeHead(200, headers);
        if (req.method === 'HEAD') return res.end();
        fs.createReadStream(target).pipe(res);
      });
    });

    server.once('error', reject);
    server.listen(0, HOST, () => {
      const address = server.address();
      resolve(`http://${HOST}:${address.port}/`);
    });
  });
}

async function createWindow() {
  const localUrl = await startLocalServer();

  mainWindow = new BrowserWindow({
    width: 1280,
    height: 900,
    minWidth: 820,
    minHeight: 740,
    show: false,
    kiosk: LINUX_KIOSK_SESSION,
    fullscreen: LINUX_KIOSK_SESSION,
    frame: !LINUX_KIOSK_SESSION,
    autoHideMenuBar: true,
    backgroundColor: '#111111',
    title: 'ApplecY',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      webSecurity: true,
      allowRunningInsecureContent: false
    }
  });

  mainWindow.once('ready-to-show', () => mainWindow.show());

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:\/\//i.test(url)) shell.openExternal(url);
    return { action: 'deny' };
  });

  mainWindow.webContents.on('will-navigate', (event, url) => {
    if (!url.startsWith(localUrl)) {
      event.preventDefault();
      if (/^https?:\/\//i.test(url)) shell.openExternal(url);
    }
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });

  await mainWindow.loadURL(localUrl);
}

app.whenReady().then(createWindow).catch((error) => {
  console.error('ApplecY failed to start:', error);
  app.quit();
});

app.on('window-all-closed', () => {
  if (server) server.close();
  if (process.platform !== 'darwin') app.quit();
});

app.on('before-quit', () => {
  if (server) server.close();
});
