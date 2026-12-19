# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

root = Path(SPECPATH)
model_pngs = []
for model_dir in (root / 'assets').glob('model_*'):
    model_pngs.extend((str(path), str(Path('assets') / model_dir.name)) for path in model_dir.glob('*') if path.is_file() and path.suffix in ('.png', '.json'))
model_pngs.append((str(root / 'assets' / 'icons' / 'model_01_tray.png'), str(Path('assets') / 'icons')))

a = Analysis(
    ['main.py'], pathex=[], binaries=[], datas=model_pngs,
    hiddenimports=[], hookspath=[], hooksconfig=[], runtime_hooks=[],
    excludes=[], noarchive=False, optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [], name='TypingCat',
    debug=False, bootloader_ignore_signals=False, strip=False, upx=True,
    upx_exclude=[], runtime_tmpdir=None, console=False,
    disable_windowed_traceback=False, argv_emulation=False,
    target_arch=None, codesign_identity=None, entitlements_file=None,
    icon=['assets/icons/icon.ico'],
)

