# Typing Cat

PNG character assets are isolated in `assets/model_<name>/`; app and tray icons live in `assets/icons/`. The tray menu discovers model folders automatically when they contain `head.png`.

## Build a Windows application folder

Run `build_exe.ps1` from PowerShell in this folder. The build creates `dist\TypingCat\TypingCat.exe` alongside an editable `dist\TypingCat\assets` folder. You can edit PNG files or add model folders there; restart the app to load the changes.
