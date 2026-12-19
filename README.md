# Typing Cat

## Create a single-file Windows executable

Run `build_exe.ps1` from PowerShell in this folder. It installs the build dependencies and creates `dist\TypingCat.exe` with Python, PySide6, pynput, and the character PNG assets bundled into one executable.

The target computer does not need Python or separately installed packages. The one-file executable extracts its bundled resources to a temporary folder while running; the user-facing deliverable remains one EXE.
