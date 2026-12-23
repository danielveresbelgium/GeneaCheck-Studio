# Private 0.9.3 RC3 • source access

Keep the Windows ZIP, Source ZIP, Sources directory and SHA256SUMS.txt together. No public offer has been made. Before any authorized distribution, provide equivalent free download access from the same location to complete corresponding source, build inputs, patches and instructions for as long as binaries are offered. Check hashes against the manifest. Sources/INDEX.txt maps upstream archive names to hashes and download URLs.

Studio is GPL-3.0-only. Retain LICENSE, THIRD_PARTY_NOTICES.md and notices including notices/RC2/index.txt. Use the GPLv3 option for PySide and Shiboken and available GPLv3 terms for Qt modules. Preserve LGPLv3 rights wherever applicable including replacement of shared libraries and debugging modifications. Replace ABI-compatible DLLs in _internal/PySide6 and _internal/shiboken6 with Studio closed. PySide Setup contains Shiboken. Qt Base contains Core, GUI, Network and Widgets. SVG, Image Formats and Translations are separate archives. certifi source is provided under MPL 2.0. Preserve BSD, MIT, Apache NOTICE, PSF history, PDFium component notices and PyInstaller exceptions. Older notice files are historical supplements. Use DEPENDENCIES.md for current pins.

Install the [Microsoft x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist) separately on Windows 11. No grant to redistribute Microsoft runtime binaries is assumed. The package excludes VC runtime, UCRT, API-set DLLs and optional Mesa software OpenGL.

## Rebuild

Extract the application source into a fresh directory. Use a private copy of [Python NuGet 3.14.11](https://api.nuget.org/v3-flatcontainer/python/3.14.11/python.3.14.11.nupkg) extracted as ZIP. In that copy alone replace tools/DLLs/sqlite3.dll with the DLL from https://sqlite.org/2026/sqlite-dll-win-x64-3550000.zip (archive SHA3-256 5f7a30b2c16df8173222e9f2d32713ee894c0b8bc71e378d5880043ed3820a14). From the application root use PowerShell with uv and the path to your copy.

    uv venv --python C:\build\tools\python.exe .venv
    uv pip install --python .venv\Scripts\python.exe -r requirements-lock.txt
    # Complete the OpenSSL preparation below first.
    .\Build.bat
    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

Output is dist/0.9.3/GeneaCheck. Regenerate native hashes after rebuilding. These steps use upstream wheels. Building the wheels from source requires their upstream toolchains. See the included source trees and [Qt for Python build guide](https://doc.qt.io/qtforpython-6/building_from_source/index.html).


## RC3 OpenSSL preparation

Start in a fresh writable copy of Sources with Git for Windows, native Perl and an x64 Visual Studio developer PowerShell. Use MSVC 14.51.36231 and Perl 5.40.5. The release builder used jom 1.1.4 with CL=/FS for parallel compilation after nmake build_generated. Serial nmake is sufficient.

    tar -xf openssl-3.5.10.tar.gz
    Set-Location openssl-3.5.10
    git apply --exclude=CHANGES.md ..\7b8b76968ed09e0d9b9e4a920f269c4b639953f9.patch ..\efa1372d949a1ceb61063aa4cd9fb89caeca1257.patch
    if ($LASTEXITCODE) {throw 'patch failure'}
    (Get-Content Configurations\10-main.conf -Raw).Replace('multilib         => "-x64"','multilib         => ""') | Set-Content Configurations\10-main.conf -NoNewline -Encoding ascii
    perl Configure VC-WIN64A shared no-asm no-autoload-config no-module
    nmake build_generated
    nmake build_libs
    $env:GC_PATCHED_SSL = (Get-Location).Path

Stop on any error. Copy the resulting libcrypto-3.dll and libssl-3.dll into the private NuGet tools/DLLs directory before creating the virtual environment. Run Build.bat in the application source root from this same shell. The script stages these DLLs again after freezing. GeneaCheck RC3 modifications dated 2026-12-23 apply vendor changes to crypto/x509/v3_addr.c, crypto/x509/v3_asid.c, ssl/ssl_local.h, ssl/statem/statem_dtls.c and test files. The CHANGES.md hunk alone is omitted because it targets another documentation baseline. The configuration change matches CPython's DLL naming. This build retains the 3.5.10 runtime string.

## Additional source and replacement instructions

Use Sources/INDEX.txt and SHA256SUMS.txt. Extract the Qt modules and PySide Setup of the same version. Follow the [Qt Windows build instructions](https://doc.qt.io/qt-6/windows-building.html) and PySide build guide above. Preserve the shared DLL layout. Release correspondence was checked by official archive checksums, runtime version, module list and comparison with published wheel contents. This does not independently reproduce the wheel builds.

The PDFium revision 5f9b5daac01fad24c0d6604d120922ce10a7b910 archive contains DEPS with repository URLs and commit pins. Follow its README with depot_tools, check out that revision and use gclient sync with the pinned DEPS. See [pypdfium2 build documentation](https://pypdfium2.readthedocs.io/en/stable/readme.html) and the supplied binding source. Use the sourcebuild-toolchained variant with no optional flags reported by the wheel. DEPS references external repositories. Confirm their accessibility and exact build configuration before offering binaries.

For lxml extract lxml-win-recipe and unpack each winlibs archive into its corresponding submodule directory (libiconv, libxml2, libxslt, zlib), stripping the outer archive folder. Follow the recipe README and build.ps1, including libiconv.patch. To relink, substitute compatible modified iconv source, rebuild the static libraries, point lxml buildlibxml.py's local library inputs to the rebuilt libraries, rebuild the lxml wheel using its source build instructions and refreeze with that wheel. Reverse engineering for debugging such changes is permitted. Preserve notices and licence texts.

## Distribution status

Keep this candidate private. Before public downloads verify the exact nested build inputs, attribution and relinking paths in COMPONENTS.md and demonstrate access from the proposed download location. GPL section 6(d) permits equivalent third-party access with clear directions beside the binary and continuing availability. No blanket requirement to mirror every compiler, reproduce identical binaries or publish private work. No public hosting has been authorized.

