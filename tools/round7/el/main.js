const {app, BrowserWindow} = require('electron');
app.whenReady().then(() => {
  const w = new BrowserWindow({x: 0, y: 0, width: 1200, height: 850});
  w.setMenuBarVisibility(false);
  w.loadURL('http://127.0.0.1:8765/');
});
