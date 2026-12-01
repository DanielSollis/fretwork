"""Real session-cookie round trip across processes, using only a local server."""
import sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PySide6.QtCore import QTimer, QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage
from guitar_practice.songs import create_song_viewer

mode = sys.argv[2]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        if mode == 'write':
            self.send_header('Set-Cookie', 'fretwork_test_session=remembered; Path=/; HttpOnly; SameSite=Lax')
        self.end_headers()
        text = 'remembered' if mode == 'write' or 'fretwork_test_session=remembered' in self.headers.get('Cookie', '') else 'missing'
        self.wfile.write(f'<html><body>{text}</body></html>'.encode())

    def log_message(self, *_):
        pass


server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
Thread(target=server.serve_forever, daemon=True).start()
app = QApplication([])
# Only this local probe uses an unrestricted page. Production navigation remains
# Songsterr-only; the test never visits Songsterr or a verification service.
with patch('guitar_practice.songs.SongsterrPage', QWebEnginePage):
    view = create_song_viewer(Path(sys.argv[1]), None)
profile = view.page().profile()
assert not profile.isOffTheRecord()
assert profile.httpCacheType() == QWebEngineProfile.HttpCacheType.DiskHttpCache
assert profile.persistentCookiesPolicy() == QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
success = False


def checked(text):
    global success
    success = text.strip() == 'remembered'
    QTimer.singleShot(500, app.quit)


def loaded(ok):
    if not ok:
        app.quit()
        return
    view.page().runJavaScript('document.body.textContent', 0, checked)


view.loadFinished.connect(loaded)
QTimer.singleShot(15000, app.quit)
view.setUrl(QUrl(f'http://127.0.0.1:{server.server_port}/'))
app.exec()
server.shutdown()
server.server_close()
assert success, f'Session cookie was not {mode}: persistent profile regression'
print(f'Browser session-cookie {mode} verified')
