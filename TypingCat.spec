# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('assets/model_chiikawa/eyes.png', 'assets/model_chiikawa'), ('assets/model_chiikawa/head.png', 'assets/model_chiikawa'), ('assets/model_chiikawa/keyboard.png', 'assets/model_chiikawa'), ('assets/model_chiikawa/keyboard_hand.png', 'assets/model_chiikawa'), ('assets/model_chiikawa/layout.json', 'assets/model_chiikawa'), ('assets/model_chiikawa/mouse.png', 'assets/model_chiikawa'), ('assets/model_chiikawa/mouse_hand.png', 'assets/model_chiikawa'), ('assets/model_chiikawa/table.png', 'assets/model_chiikawa'), ('assets/model_goblin/eyes.png', 'assets/model_goblin'), ('assets/model_goblin/head.png', 'assets/model_goblin'), ('assets/model_goblin/keyboard.png', 'assets/model_goblin'), ('assets/model_goblin/keyboard_hand.png', 'assets/model_goblin'), ('assets/model_goblin/layout.json', 'assets/model_goblin'), ('assets/model_goblin/mouse.png', 'assets/model_goblin'), ('assets/model_goblin/mouse_hand.png', 'assets/model_goblin'), ('assets/model_goblin/table.png', 'assets/model_goblin'), ('assets/icons/model_01_tray.png', 'assets/icons')],
    hiddenimports=[],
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
    name='TypingCat',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets/icons/icon.ico'],
)
