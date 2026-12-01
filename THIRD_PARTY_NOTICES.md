# Third-party software

Fretwork includes unmodified, dynamically linked PySide6 6.7.0, Shiboken6 6.7.0,
and Qt 6.7.0 libraries from The Qt Company and contributors. They are used under
the GNU Lesser General Public License version 3, with the applicable Qt
exceptions. License texts are in `licenses/`. Source code for these components:

- https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.7.0-src/
- https://download.qt.io/archive/qt/6.7/6.7.0/submodules/
- https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v6.7.0

You may modify these libraries and reverse engineer this application to debug
those modifications. The Python application source and build recipe accompany
this executable; rebuilding against compatible modified PySide6/Qt libraries
recombines the application with your changes. The PyInstaller folder build keeps
its dynamically loaded libraries in the `_internal` folder beside the executable.

Python 3.12.3 is Copyright Python Software Foundation and contributors; see
`licenses/PYTHON-LICENSE.txt`. https://www.python.org/downloads/release/python-3123/

PyInstaller 6.22.3 is distributed under GPL v2 or later with an exception allowing
distribution of bundled applications under their own terms. Its bootloader is
included in the executable. See `licenses/PYINSTALLER-COPYING.txt` and
https://github.com/pyinstaller/pyinstaller/tree/v6.22.3 for source.

No Oolimo source code, artwork, or recorded audio is included.

The Songs viewer uses Qt WebEngine and Chromium. Chromium's license is in
`licenses/CHROMIUM-LICENSE.txt`; additional component notices and source are
available through Qt's WebEngine licensing documentation and source archive:
https://doc.qt.io/qt-6.7/qtwebengine-licensing.html
https://download.qt.io/archive/qt/6.7/6.7.0/submodules/
Songsterr pages and notation are loaded from the official online service and
are not bundled with Fretwork.

The practice PDFs in `assets/practices/sources/` were supplied by the user and
are credited to Bradley Hall. The level notation images are derived from those
PDFs for use in this personal practice app; the source documents are preserved.

The Punisher exercise and its original three-page tab are by Ben Eller. The PDF
was publicly available as an attachment to the creator's own post:
https://www.patreon.com/BenEllerGuitars/posts/punisher-best-158077599
The original is preserved in `assets/practices/sources/ben_eller_punisher.pdf`.
