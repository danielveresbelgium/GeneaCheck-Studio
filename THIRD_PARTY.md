# Distribution notices

GeneaCheck Studio 0.8.0 is GPL-3.0-only. The GPL licence in LICENSE applies to the project's original work. No ownership of third-party libraries, fonts or archive content is claimed. Preserve the licence texts in notices/ when distributing binaries. Component versions below describe the Windows build.

## Runtime

| Component | Terms and source |
|---|---|
| CPython 3.13.13 | [Python licence and history](https://docs.python.org/3/license.html), PSF and historical notices in Python-3.13.13.txt. [Source](https://www.python.org/ftp/python/3.13.13/). |
| PySide6 Essentials, Shiboken6 and Qt 6.10.2 | Open-source Qt distribution. Bindings under GPL-3.0, applicable Qt libraries under LGPL-3.0 or GPL-3.0. See LICENSE and notices/LGPL-3.0.txt. Qt includes separately licensed code including compression, fonts, image codecs and text layout. Attribution extracts in notices/ cover a superset of the shipped plugins. |
| pypdfium2 4.30.0 and PDFium | [Binding](https://github.com/pypdfium2-team/pypdfium2) under BSD-3-Clause or Apache-2.0. PDFium BSD-style and individual component licences in the wheel notices including LicenseRef-PdfiumThirdParty.txt. |
| ReportLab 5.1.3 | BSD-style terms, see notices/reportlab-5.1.3. No ReportLab sample fonts bundled. |
| python-docx 1.2.0, openpyxl 3.1.5, et_xmlfile 2.0.0, charset-normalizer 3.5.3 | MIT and included component notices. The DOCX default template comes from python-docx. |
| lxml 6.2.1 | BSD-3-Clause plus ElementTree, libxml2, libxslt and other notices in LICENSES.txt. |
| Pillow 13.0.0 | MIT-CMU and the wheel's bundled codec notices. |
| typing_extensions 4.16.0 and packaging 26.4 | PSF-2.0 and Apache-2.0 or BSD-2-Clause respectively. |
| Native support libraries | OpenSSL 3.5.6 under Apache-2.0, libffi under MIT, SQLite 3.50.4 in the public domain, Mesa software rendering under its component terms. Windows runtime DLLs are Microsoft redistributables under their own terms. Windows system fonts are accessed at runtime. |
| PyInstaller 6.22.3 | [Bootloader distribution exception](https://pyinstaller.org/en/stable/license.html). See notices/pyinstaller-6.22.3/COPYING.txt. Development tools and the virtual environment are excluded. |

Python package versions and corresponding source downloads are available through [PyPI](https://pypi.org/). Qt DLLs and plugins are separate files. You may replace the libraries with compatible modified builds and reverse-engineer for debugging modifications. No signature check prevents replacement. Use the build instructions in README.md to regenerate the application.

## Qt corresponding source

The GitHub release includes unmodified upstream 6.10.2 source archives for Qt Base, SVG, Image Formats, Translations and PySide Setup (including Shiboken). Checksums were compared with the Qt download service. Upstream mirrors are [Qt submodules](https://download.qt.io/archive/qt/6.10/6.10.2/submodules/) and [Qt for Python](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.10.2-src/). The release source tree includes the Windows build scripts, dependency pins and SVG artwork.

## Project material

Original SVG and generated ICO and PNG, fictional GEDCOM examples and synthetic screenshots are included under the project licence. No AI model weights, user records, real archive scans or third-party website content are supplied. External services and user-selected models have separate terms.
