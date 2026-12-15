# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules

hidden = (collect_submodules('comtypes')
          + collect_submodules('pycaw')
          + collect_submodules('psutil')
          + collect_submodules('reso_hub'))

a = Analysis(
    ['Studio_Master_Suite.py'],
    pathex=[],
    binaries=[],
    datas=[('assets/reso_hub.png', 'assets'), ('assets/reso_hub.ico', 'assets')],
    hiddenimports=hidden,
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
    name='Studio_Server_Master_Suite_v1.5',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=True,
    version='version_info.txt',
    icon='assets/reso_hub.ico',
)
