# CUSTOM — Frost Edition

Windows 11 network and system manager. This is a source project; the Windows EXE is built on a Windows 10/11 machine.

## Safety model
- Read-only inventory by default.
- Before a network-changing action, saves a timestamped JSON snapshot under `%LOCALAPPDATA%\CUSTOM-Frost\backups`.
- Shows a confirmation before actions that may interrupt connectivity.
- Never changes BIOS/firmware serials, disk serials, motherboard UUIDs, Windows activation identifiers, or anti-cheat / ban identifiers.
- Restore currently restores adapter IPv4 mode/address/gateway and DNS where the snapshot contains enough data.
- Winsock reset is explicitly marked as requiring a reboot.

## Requirements
- Windows 11 (64-bit), Python 3.11+
- `pip install -r requirements.txt`

## Run
`python main.py`

Run as Administrator for network changes. Read-only diagnostics work without elevation.

## Build EXE (on Windows)
Run `build_windows.bat`. Output: `dist\CUSTOM-Frost.exe`.

The EXE is not included because this project must be packaged on Windows against Windows runtime dependencies.

## Cloud build (no local BAT required)
1. Upload this project to a GitHub repository (the default branch should be `main`).
2. Open the repository's **Actions** tab.
3. Select **Build CUSTOM Frost for Windows** and click **Run workflow** (or push a commit to `main`).
4. When the run finishes, open it and download the artifact named **CUSTOM-Frost-Windows-x64**.
5. Extract the artifact; it contains `CUSTOM-Frost.exe`.

The workflow builds a single-file, 64-bit Windows executable on a GitHub-hosted Windows runner. The artifact is retained for 14 days. The EXE still needs to be tested on a real Windows 11 PC before relying on network-changing features.
[![Build CUSTOM Frost for Windows](https://github.com/MrEv0x/Spoofer-windows/actions/workflows/main.yml/badge.svg?branch=main)](https://github.com/MrEv0x/Spoofer-windows/actions/workflows/main.yml)
