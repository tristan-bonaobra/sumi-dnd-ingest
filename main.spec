from pathlib import Path
from PyInstaller.utils.hooks import collect_all

# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.hooks import collect_all

datas = [('config.toml', '.'), ('dm', 'dm')]
binaries = []
hiddenimports = []
datas += collect_data_files('dnd_ingest')
tmp_ret = collect_all('tabulate')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]

# Automatically grab every .sql file anywhere inside src/dnd_ingest
datas += [
    (str(p), str(p.parent.relative_to('src')))
    for p in Path('src/dnd_ingest').rglob('*.sql')
]

a = Analysis(
    ['src/dnd_ingest/main.py'],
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
    a.binaries,
    a.datas,
    [],
    name='main',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)