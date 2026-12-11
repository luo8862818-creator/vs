# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.hooks import copy_metadata

datas = [('C:\\Users\\15737\\Desktop\\all\\API\\tests', 'tests')]
hiddenimports = ['conftest']
datas += collect_data_files('pytest_yaml')
datas += copy_metadata('pytest-yaml-sanmu')
datas += copy_metadata('allure-pytest')
datas += copy_metadata('pytest')
hiddenimports += collect_submodules('src')
hiddenimports += collect_submodules('pytest_yaml_sanmu')
hiddenimports += collect_submodules('pytest_yaml')
hiddenimports += collect_submodules('jinja2')
hiddenimports += collect_submodules('allure_pytest')


a = Analysis(
    ['C:\\Users\\15737\\Desktop\\all\\API\\run_tests.py'],
    pathex=['C:\\Users\\15737\\Desktop\\all\\API'],
    binaries=[],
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
    name='API_智能服装小程序_20260803',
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
