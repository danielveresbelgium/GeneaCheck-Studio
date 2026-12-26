# 1.0.2 | Replace GNU libiconv in lxml on Windows x64

The lxml 6.2.1 source in Sources/lxml-6.2.1.tar.gz sets the Windows static dependency versions in pyproject.toml. The Windows recipe builds the archive consumed as iconv_a.lib. The relevant replacement unit in the frozen package is the lxml extension set. No freestanding iconv DLL is required.

## Materials and rights

[LGPL 2.1 §6](https://opensource.org/license/lgpl-2-1) permits the recipient to change the library, relink the work for personal use and reverse engineer it to debug changes. Retain the GNU libiconv licence, copyright and the prominent notice in README.md. Supply the library, its build changes and the relinkable work under §6(a) or equivalent download access under §6(d). Source for the relinkable work can substitute for object files if it actually permits relinking. A successful vendor demonstration is useful evidence but is not a separate condition. Further distribution of modifications must respect §§1–2 and applicable terms of other components.

The original RC3 Sources directory supplies all six inputs. Verify its INDEX.txt against Compliance/RC3-SHA256SUMS.txt before use.

| Archive | Revision or version |
|---|---|
| lxml-6.2.1.tar.gz | CPython 3.14 x64 wheel source |
| lxml-win-recipe.tar.gz | [2026.11.23](https://github.com/lxml/libxml2-win-binaries/releases/tag/2026.11.23), includes libiconv.patch |
| winlibs-libiconv.tar.gz | 1.19, accac417318a3eef7402685a268cab8037e62ba1 |
| winlibs-libxml2.tar.gz | 2.11.9, c8797dc3b7964fabdb94d0b3176afb461afbd40b |
| winlibs-libxslt.tar.gz | 1.1.45, c0076eaa6e0d1f99e01107e8db225a308eb1e543 |
| winlibs-zlib.tar.gz | 1.4, cf7eb981cf4fce56a88608c68fd3f255a2c452c9 |

## Tested procedure for Windows 11 x64

Use the helper beside this document in the extracted Source ZIP root GeneaCheck. The files under Compliance are unchanged RC3 records. The old helper there misses three required static macros. The root helper passes them via CL to avoid DLL import errors when using --static. Only work on a fresh short path outside Git. Stop at any error and use a fresh directory for retries.

Use PowerShell 7, Git, CPython 3.14.11 x64 with headers and import libraries, Visual Studio 18 Community with C++ x64 MSVC 14.51.36231, Windows SDK 10.0.26100.0 and Windows Script Host with JScript. Keep the same compiler servicing version throughout. These scratch edits select the installed compiler, SDK and JScript engine and use Compress-Archive in place of Pscx. They do not change the distributed application.

```powershell
$work = 'D:\IconvLab'
if (Test-Path $work) { throw 'Use an unused folder' }
py -3.14 .\relink.py prepare .\Sources $work
if ($LASTEXITCODE) { throw 'Preparation failed' }
$p = "$work\recipe\build.ps1"
(Get-Content $p -Raw).Replace('14.52','14.51').Replace('Import-Module Pscx','').Replace('Write-Zip  ','Compress-Archive  ').Replace(' /p:Configuration=Release',' /p:WindowsTargetPlatformVersion=10.0 /p:Configuration=Release').Replace('cscript configure.js','cscript //E:JScript configure.js') | Set-Content $p
$p = "$work\lxml\buildlibxml.py"
(Get-Content $p -Raw).Replace('14.44','14.51') | Set-Content $p
```

Edit recipe/libiconv/source as desired. For a disposable proof only, change the first CP1252 entry from euro to snowman. Never use this altered encoding on real records.

```powershell
$p = "$work\recipe\libiconv\source\lib\cp1252.h"
(Get-Content $p -Raw).Replace('0x20ac,','0x2603,') | Set-Content $p -Encoding ascii
pwsh -NoProfile -File "$work\recipe\build.ps1" -x64 -toolset 14.51
if ($LASTEXITCODE) { throw 'Library build failed' }
uv venv --python 3.14.11 "$work\venv"
$python = "$work\venv\Scripts\python.exe"
uv pip install --python $python setuptools wheel Cython==3.3.2
if ($LASTEXITCODE) { throw 'Build prerequisites failed' }
& $python .\relink.py link $work
if ($LASTEXITCODE) { throw 'Link failed' }
$wheel = @(Get-ChildItem "$work\lxml\dist\lxml-*.whl")
if ($wheel.Count -ne 1) { throw 'Expected one wheel' }
uv pip install --python $python --no-deps $wheel[0].FullName
if ($LASTEXITCODE) { throw 'Installation failed' }
& $python -c 'from lxml import etree as e; print(e.__file__); print(hex(ord(e.fromstring(b"<a>\x80</a>",e.XMLParser(encoding="windows-1252")).text)))'
```

Install uv separately or use py -3.14 -m venv and that environment's python -m pip. Never enable --static-deps, which can download stock libraries. The helper selects compiler-qualified local archives, checks five static libraries and sets include and library directories. Only use trusted local builds.

The original wheel printed 0x20ac. The locally built wheel printed 0x2603 with the same probe. A private Studio copy with all seven replacements passed --smoke-test. The release retains the original wheel. Independent compilation on another system remains outstanding.

To use the modified extension without rebuilding Studio, extract a fresh private copy of the Windows ZIP. With that copy closed, replace the seven lxml PYD files listed in Compliance/Native-provenance.csv under GeneaCheck/_internal/lxml, preserving subdirectories and ABI filenames. Use the corresponding files from the build environment's Lib/site-packages/lxml directory. Do not mix ABI versions. Test the copy on synthetic data. Original package hashes no longer apply to that private copy. Alternatively follow 1.0.2 SOURCE-ACCESS.md and install your replacement wheel after the lockfile installation and before freezing. Use the original release files for rollback.

