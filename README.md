# Typing Cat

PNG character assets are isolated in `assets/model_<name>/`; app and tray icons live in `assets/icons/`. The tray menu discovers model folders automatically when they contain `head.png`.

## Build a single-file Windows executable

Run `build_exe.ps1` from PowerShell in this folder. The script bundles Python, PySide6, pynput, all model folders, and the active tray icon into `dist\TypingCat.exe`.
