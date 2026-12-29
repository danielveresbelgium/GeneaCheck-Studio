# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.hooks import collect_all

datas = [('app/legacy.json', 'app'), ('app/reference.json', 'app'), ('examples/welcome.ged', 'examples'), ('assets/geneacheck.ico', 'assets')]
binaries = []
hiddenimports = ['tzdata']
datas += collect_data_files('tzdata')
datas += collect_data_files('docx')
tmp_ret = collect_all('pypdfium2_raw')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='GeneaCheck',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version='version_info.txt',
    icon=['assets/geneacheck.ico'],
)
cli = Analysis(['cli.py'], excludes=['PySide6','docx','reportlab','pypdfium2','openpyxl'])
console = EXE(PYZ(cli.pure), cli.scripts, [], exclude_binaries=True,
              name='geneacheck-cli', console=True, upx=False,
              version='cli_version.txt', icon=['assets/geneacheck.ico'])
server = Analysis(['mcp_server.py'], excludes=['PySide6','docx','reportlab','pypdfium2','openpyxl'])
mcp_exe = EXE(PYZ(server.pure),server.scripts,[],exclude_binaries=True,name='geneacheck-mcp',console=True,upx=False,version='mcp_version.txt',icon=['assets/geneacheck.ico'])
coll = COLLECT(
    mcp_exe,server.binaries,server.datas,
    console, cli.binaries, cli.datas,
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='GeneaCheck',
)
