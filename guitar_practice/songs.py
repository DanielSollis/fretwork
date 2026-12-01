"""A saved Songsterr URL library with the official online tab viewer."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, unquote

from PySide6.QtCore import Qt, QUrl, QTimer
from PySide6.QtGui import QDesktopServices
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTreeWidget, QTreeWidgetItem, QFrame, QSplitter, QComboBox, QSizePolicy)

EXAMPLE_URL = 'https://www.songsterr.com/a/wsa/opeth-grand-conjuration-tab-s49528'


def normalize_song_url(value):
    if not isinstance(value, str):
        raise ValueError('Paste a Songsterr tab URL.')
    value = value.strip()
    if not re.match(r'^[a-z][a-z0-9+.-]*://', value, re.I):
        value = 'https://' + value
    try:
        parsed = urlsplit(value)
        valid_host = parsed.hostname in ('www.songsterr.com', 'songsterr.com')
        if parsed.scheme not in ('http', 'https') or not valid_host or parsed.username or parsed.password or parsed.port not in (None, 80, 443):
            raise ValueError()
        match = re.fullmatch(r'/a/wsa/([a-zA-Z0-9_%~-]*?s([1-9][0-9]*)(?:t[0-9]+)?)/?', parsed.path)
        if not match or len(parsed.path) > 500:
            raise ValueError()
        url = urlunsplit(('https', 'www.songsterr.com', '/a/wsa/' + match[1], '', ''))
        return int(match[2]), url
    except (ValueError, AttributeError):
        raise ValueError('Paste a Songsterr tab URL such as songsterr.com/a/wsa/song-tab-s12345.') from None


def fallback_title(url):
    slug = unquote(urlsplit(url).path.rsplit('/', 1)[-1])
    slug = re.sub(r'(?:-tab)?-?s[0-9]+(?:t[0-9]+)?$', '', slug).replace('-', ' ').strip()
    return slug.title() or 'Songsterr tab'


def parse_page_title(title):
    match = re.fullmatch(r'(.+?) Tab by (.+?)(?:\s*[|–-]\s*Songsterr.*)?', title.strip())
    if match:
        return match[1].strip()[:200], match[2].strip()[:200]
    return None


class SongLibrary:
    def __init__(self, path):
        self.path = Path(path)
        self.songs = []
        self.load_error = ''
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(data, dict) or data.get('version') != 1 or not isinstance(data.get('songs'), list):
                raise ValueError('Unsupported song library format.')
            seen = set()
            for item in data['songs']:
                if not isinstance(item, dict):
                    continue
                try:
                    song_id, url = normalize_song_url(item.get('url', ''))
                except (ValueError, TypeError):
                    continue
                if song_id in seen:
                    continue
                seen.add(song_id)
                title = item.get('title')
                artist = item.get('artist')
                self.songs.append({'id': song_id, 'url': url,
                                   'title': title[:200] if isinstance(title, str) and title.strip() else fallback_title(url),
                                   'artist': artist[:200] if isinstance(artist, str) else ''})
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as exc:
            self.load_error = 'Could not read the song library: ' + str(exc)

    def persist(self, songs):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        temporary.write_text(json.dumps({'version': 1, 'songs': songs}, ensure_ascii=False, indent=2), encoding='utf-8')
        temporary.replace(self.path)
        self.songs = songs

    def add(self, value, title=None, artist=''):
        song_id, url = normalize_song_url(value)
        for index, item in enumerate(self.songs):
            if item['id'] == song_id:
                return index
        song = {'id': song_id, 'url': url, 'title': title or fallback_title(url), 'artist': artist}
        self.persist(self.songs + [song])
        return len(self.songs) - 1

    def update_metadata(self, song_id, title, artist):
        updated = [dict(item, title=title, artist=artist) if item['id'] == song_id else item for item in self.songs]
        if updated != self.songs:
            self.persist(updated)

    def remove(self, index):
        if 0 <= index < len(self.songs):
            self.persist(self.songs[:index] + self.songs[index + 1:])


class SongsterrPage(QWebEnginePage):
    def acceptNavigationRequest(self, url, navigation_type, is_main_frame):
        if not is_main_frame or url.toString() == 'about:blank':
            return True
        if url.scheme() == 'https' and (url.host() == 'songsterr.com' or url.host().endswith('.songsterr.com')):
            return True
        if navigation_type == QWebEnginePage.NavigationType.NavigationTypeLinkClicked and url.scheme() in ('https', 'http'):
            QDesktopServices.openUrl(url)
        return False


def create_song_viewer(storage_folder, parent):
    view = QWebEngineView(parent)
    # Qt's default profile is private: setting its storage path does not make
    # cookies persistent. A named profile retains normal website sessions.
    storage_folder = Path(storage_folder).resolve()
    storage_folder.mkdir(parents=True, exist_ok=True)
    profile = QWebEngineProfile('FretworkSongsterr', view)
    profile.setPersistentStoragePath(str(storage_folder / 'storage'))
    profile.setCachePath(str(storage_folder / 'cache'))
    profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
    profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
    page = SongsterrPage(profile, view)
    page.newWindowRequested.connect(lambda request: QDesktopServices.openUrl(request.requestedUrl()) if request.requestedUrl().scheme() in ('https', 'http') else None)
    view.setPage(page)
    # Flush the on-disk profile before QApplication exits, after releasing its
    # page. Qt processes these deferred deletions during aboutToQuit.
    app = QApplication.instance()
    app.aboutToQuit.connect(page.deleteLater)
    app.aboutToQuit.connect(profile.deleteLater)
    return view


class SongsPage(QWidget):
    def __init__(self, storage_path, viewer_factory=None):
        super().__init__()
        self.library = SongLibrary(storage_path)
        self.viewer_factory = viewer_factory or create_song_viewer
        self.viewer = None
        self.viewed_url = ''
        self.active = False
        self.page_ready = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(12)
        import_row = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText('Paste a Songsterr tab URL…')
        self.url_input.setAccessibleName('Songsterr tab URL')
        self.url_input.returnPressed.connect(self.add_song)
        import_row.addWidget(self.url_input, 1)
        self.add_button = QPushButton('Add song')
        self.add_button.setObjectName('primary')
        self.add_button.clicked.connect(self.add_song)
        import_row.addWidget(self.add_button)
        layout.addLayout(import_row)
        self.status = QLabel(self.library.load_error or 'Songs are saved locally. Songsterr notation and playback require internet.')
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        left = QFrame()
        left.setObjectName('panel')
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(12, 14, 12, 12)
        left_layout.addWidget(QLabel('SAVED SONGS'))
        self.song_list = QTreeWidget()
        self.song_list.setHeaderHidden(True)
        self.song_list.setExpandsOnDoubleClick(False)
        self.song_list.setAccessibleName('Saved songs grouped by collapsible band')
        self.song_list.setStyleSheet('QTreeWidget { background: #f8fafb; border: none; outline: none; font-size: 12px; } QTreeWidget::item { padding: 6px; } QTreeWidget::item:selected { background: #e4f2eb; color: #182b36; }')
        self.song_list.setMinimumWidth(180)
        self.song_list.currentItemChanged.connect(self.selection_changed)
        self.song_list.itemClicked.connect(self.toggle_band)
        left_layout.addWidget(self.song_list, 1)
        self.remove_button = QPushButton('Remove selected song')
        self.remove_button.clicked.connect(self.remove_song)
        left_layout.addWidget(self.remove_button)
        splitter.addWidget(left)
        right = QFrame()
        right.setObjectName('panel')
        self.right_layout = QVBoxLayout(right)
        self.right_layout.setContentsMargins(12, 12, 12, 12)
        controls = QHBoxLayout()
        self.song_title = QLabel('Choose a song')
        self.song_title.setTextFormat(Qt.TextFormat.PlainText)
        self.song_title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.song_title.setStyleSheet('font-weight: 600; font-size: 16px;')
        controls.addWidget(self.song_title, 1)
        self.zoom = QComboBox()
        self.zoom.addItems(['75%', '90%', '100%', '110%', '125%', '150%'])
        self.zoom.setCurrentText('100%')
        self.zoom.setAccessibleName('Song viewer zoom')
        self.zoom.currentTextChanged.connect(self.set_zoom)
        controls.addWidget(self.zoom)
        self.reload_button = QPushButton('Reload')
        self.reload_button.clicked.connect(self.reload)
        controls.addWidget(self.reload_button)
        self.browser_button = QPushButton('Open in browser')
        self.browser_button.clicked.connect(self.open_browser)
        controls.addWidget(self.browser_button)
        self.right_layout.addLayout(controls)
        self.placeholder = QLabel('Add a Songsterr URL to view its tab here.')
        self.placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.placeholder.setMinimumHeight(390)
        self.right_layout.addWidget(self.placeholder, 1)
        splitter.addWidget(right)
        splitter.setSizes([220, 900])
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)
        self.load_timer = QTimer(self)
        self.load_timer.setSingleShot(True)
        self.load_timer.setInterval(30000)
        self.load_timer.timeout.connect(lambda: self.status.setText('Still loading Songsterr. Check your connection, or use Reload / Open in browser.'))
        self.refresh_list()

    def selected_song_index(self):
        item = self.song_list.currentItem()
        index = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        return index if isinstance(index, int) else -1

    def selection_changed(self, *_):
        index = self.selected_song_index()
        self.remove_button.setEnabled(index >= 0)
        self.browser_button.setEnabled(index >= 0)
        self.select_song(index)

    def toggle_band(self, item, _column):
        if item.parent() is None:
            item.setExpanded(not item.isExpanded())

    def refresh_list(self, selected=None, reveal_selected=False):
        expanded = {self.song_list.topLevelItem(i).text(0).casefold()
                    for i in range(self.song_list.topLevelItemCount())
                    if self.song_list.topLevelItem(i).isExpanded()}
        current = self.song_list.currentItem()
        reveal_selected = reveal_selected or bool(current and current.parent()
            and current.parent().isExpanded() and self.selected_song_index() == selected)
        self.song_list.blockSignals(True)
        self.song_list.clear()
        previous_band = None
        selected_item = None
        songs = sorted(enumerate(self.library.songs), key=lambda entry: (
            (entry[1]['artist'].strip() or 'Unknown band').casefold(), entry[1]['title'].casefold()))
        for index, song in songs:
            band = song['artist'].strip() or 'Unknown band'
            if band.casefold() != previous_band:
                heading = QTreeWidgetItem([band])
                font = heading.font(0)
                font.setBold(True)
                heading.setFont(0, font)
                self.song_list.addTopLevelItem(heading)
                previous_band = band.casefold()
            item = QTreeWidgetItem(heading, [song['title']])
            item.setData(0, Qt.ItemDataRole.UserRole, index)
            item.setToolTip(0, song['url'])
            if index == selected:
                selected_item = item
        for i in range(self.song_list.topLevelItemCount()):
            heading = self.song_list.topLevelItem(i)
            heading.setExpanded(heading.text(0).casefold() in expanded or bool(
                reveal_selected and selected_item and selected_item.parent() is heading))
        # Selecting a hidden child makes Qt expand its band during layout.
        # Keep closed bands closed and restore selection only when visible.
        if selected_item and selected_item.parent().isExpanded():
            self.song_list.setCurrentItem(selected_item)
        self.song_list.blockSignals(False)
        self.remove_button.setEnabled(self.selected_song_index() >= 0)
        self.reload_button.setEnabled(bool(self.library.songs))
        self.browser_button.setEnabled(self.selected_song_index() >= 0)

    def activate(self):
        self.active = True
        self.select_song(self.selected_song_index())

    def add_song(self):
        try:
            index = self.library.add(self.url_input.text())
        except (ValueError, OSError) as exc:
            self.status.setText('Could not add song: ' + str(exc))
            return
        self.refresh_list(index, reveal_selected=True)
        self.select_song(index)

    def select_song(self, index):
        if not 0 <= index < len(self.library.songs):
            return
        song = self.library.songs[index]
        self.song_title.setText(song['title'] + (' · ' + song['artist'] if song['artist'] else ''))
        self.song_title.setToolTip(self.song_title.text())
        self.url_input.setText(song['url'])
        if not self.active:
            return
        if self.viewer is None:
            self.viewer = self.viewer_factory(self.library.path.parent / 'songsterr_browser', self)
            self.viewer.setMinimumHeight(390)
            self.viewer.loadStarted.connect(self.loading)
            self.viewer.loadFinished.connect(self.loaded)
            self.viewer.titleChanged.connect(self.title_changed)
            self.viewer.urlChanged.connect(self.url_changed)
            self.right_layout.addWidget(self.viewer, 1)
            self.placeholder.hide()
            self.set_zoom(self.zoom.currentText())
        self.viewer.show()
        if self.viewed_url != song['url']:
            self.viewed_url = song['url']
            self.viewer.setUrl(QUrl(song['url']))

    def loading(self):
        self.page_ready = False
        if not self.viewed_url:
            return
        self.status.setText('Loading the official Songsterr viewer…')
        self.load_timer.start()

    def loaded(self, ok):
        self.load_timer.stop()
        self.page_ready = ok
        if not self.viewed_url:
            return
        self.status.setText('Online tab · Songsterr. Saved song links remain available between sessions.' if ok else 'Could not load Songsterr. Your song is saved; check your connection or use Open in browser.')
        if ok:
            self.title_changed(self.viewer.title())

    def url_changed(self, url):
        try:
            _, normalized = normalize_song_url(url.toString())
        except ValueError:
            return
        self.viewed_url = normalized
        self.url_input.setText(normalized)

    def title_changed(self, title):
        if not self.page_ready:
            return
        metadata = parse_page_title(title)
        if not metadata:
            return
        name, artist = metadata
        self.song_title.setText(name + ' · ' + artist)
        self.song_title.setToolTip(self.song_title.text())
        try:
            song_id, _ = normalize_song_url(self.viewed_url)
            current_id, _ = normalize_song_url(self.viewer.url().toString())
            if current_id != song_id:
                return
            index = self.selected_song_index()
            self.library.update_metadata(song_id, name, artist)
            self.refresh_list(index)
        except (ValueError, OSError) as exc:
            self.status.setText('The tab is open, but its title could not be saved: ' + str(exc))

    def reload(self):
        if self.viewer:
            self.viewer.reload()
        else:
            self.activate()

    def set_zoom(self, text):
        if self.viewer:
            self.viewer.setZoomFactor(int(text.rstrip('%')) / 100)

    def open_browser(self):
        index = self.selected_song_index()
        if 0 <= index < len(self.library.songs):
            QDesktopServices.openUrl(QUrl(self.viewed_url or self.library.songs[index]['url']))

    def remove_song(self):
        index = self.selected_song_index()
        if not 0 <= index < len(self.library.songs):
            return
        try:
            self.library.remove(index)
        except OSError as exc:
            self.status.setText('Could not remove song: ' + str(exc))
            return
        next_index = min(index, len(self.library.songs) - 1)
        self.refresh_list(next_index)
        if next_index >= 0:
            self.select_song(next_index)
        else:
            self.load_timer.stop()
            self.viewed_url = ''
            if self.viewer:
                self.viewer.stop()
                self.viewer.setUrl(QUrl('about:blank'))
                self.viewer.hide()
            self.placeholder.show()
            self.song_title.setText('Choose a song')
            self.url_input.clear()
            self.status.setText('No saved songs. Add a Songsterr URL to begin.')

    def shutdown(self):
        self.load_timer.stop()
        if self.viewer:
            self.viewer.stop()
            self.viewer.page().setAudioMuted(True)
