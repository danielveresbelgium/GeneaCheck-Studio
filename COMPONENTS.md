# 1.0.8 distribution matrix

Studio remains GPL-3.0-only. See LICENSE, DEPENDENCIES.md (all 49 pins including build tools), Native-files.csv (84 payload files), notices/ and SOURCE-ACCESS.md. The source index gives hashes and locations. Keep notices with the binaries. The older RC2 directory name in notices refers to the same Qt archives.

|Component|Terms and action|Evidence or remaining condition|
|---|---|---|
|Studio, icons, examples, catalogues|[GPLv3 §§1,4–6](https://opensource.org/license/gpl-3.0). Supply preferred source, notices and necessary build scripts.|Source ZIP, build instructions and patches. Retain modification history.|
|Qt 6.12.1 Core, GUI, Network, Widgets, SVG, platform, TLS and image plugins|GPLv3 where offered. Preserve [LGPLv3 §4](https://opensource.org/license/lgpl-3-0) replacement, modification and debugging rights where applicable. Keep licence texts and notices.|Qt Base, SVG, Image Formats and Translations archives. Qt attribution records under notices/RC2. Separate loadable libraries.|
|[PySide6 Essentials and Shiboken](https://doc.qt.io/qtforpython-6/) 6.12.1|GPLv3 option. Preserve original terms and source.|PySide Setup source includes Shiboken. Release wheel hashes and Qt checksums under evidence. No commercial licence required on this route.|
|Python 3.14.11, libffi 3.4.4, Expat 2.11.0, SQLite 3.55.0|PSF and historical notices, MIT, MIT, public domain respectively.|Python licence history and libffi notice. See Python source Modules and PCbuild, standalone archives and SQLite release source.|
|OpenSSL 3.5.10 with two backports|[Apache 2 §4](https://www.apache.org/licenses/LICENSE-2.0). Preserve licence and upstream notices and identify modifications.|See notices/OpenSSL-3.5.10-patched.txt and SOURCE-ACCESS.md. Original sources plus patches and naming adjustment.|
|pypdfium2 5.16.0 and PDFium 161.0.8216.0|BSD-3-Clause binding option and PDFium BSD terms plus individual licences.|Keep notices/pypdfium2-5.16.0/BUILD_LICENSES including ICU, FreeType, OpenJPEG, TIFF, JPEG, HarfBuzz, LCMS, LLVM and compression notices. Source revision and DEPS provided. See Compliance/PDFium-pins.csv for external checkouts.|
|lxml 6.2.1, libxml2 2.11.9, libxslt 1.1.45, zlib 1.4, libiconv 1.19|BSD/MIT, zlib and [LGPL 2.1 §6](https://opensource.org/license/lgpl-2-1) for static iconv. Allow relinking and debugging.|See notices/wheels/lxml and notices/libiconv-LGPL-2.1.txt. Winlibs source pins, build recipe and patch included. See RELINK.md.|
|Pillow 13.0.0|HPND and bundled terms. Keep notices/wheels/pillow/licenses/LICENSE.|Separate sources for FreeType 2.14.3, LCMS 2.19.1, libavif 1.4.2, WebP 1.6.0, libjpeg-turbo 3.2.0, zlib-ng 2.3.3, OpenJPEG 2.5.4 and TIFF 4.7.2. See Compliance/Codec-sources.csv and Codec-notices.txt.|
|certifi 2026.11.20|[MPL 2 §§3.1–3.3](https://www.mozilla.org/en-US/MPL/2.0/). Keep MPL notices and offer covered files in source form.|Unmodified certifi source in Sources.|
|PyInstaller 6.22.3 and hooks|[Bootloader exception](https://pyinstaller.org/en/stable/license.html). Retain exception and applicable licences.|Standard bootloader. Build-only tools do not automatically require distribution.|
|MCP, exports, pywin32, rpds, pydantic-core and remaining packages|See version-by-version DEPENDENCIES.md and notices/wheels. Preserve copyright, disclaimer, attribution and applicable Apache notices.|Pinned source archives, including pywin32 tag b312. See Compliance/Rust-sources.csv and Rust-notices.txt.|
|Microsoft runtime and system fonts|[Microsoft redistribution rules](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files). Separate system prerequisites.|No VC runtime, UCRT, API-set DLLs, Mesa fallback or Windows fonts redistributed.|

## Time zone data

tzdata 2026.6 (Apache-2.0) with IANA data. Retain notices/tzdata including LICENSE and licenses/LICENSE_APACHE.


## Windows installer

Inno Setup 6.7.3 by Jordan Russell and Martijn Laan, https://jrsoftware.org/. Installer technology only. Keep original copyright notices and notices/Inno-Setup.txt.
