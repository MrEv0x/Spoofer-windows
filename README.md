# FROST SPOOFER — Frost Edition

A Windows 10 (22H2 or later) / Windows 11 x64 network diagnostics and recovery utility with a Frost-themed desktop interface.

## Safety model
- Read-only system inventory by default.
- Creates a timestamped JSON network snapshot before supported network changes.
- Confirms actions that can interrupt connectivity.
- Includes DNS management, DHCP renewal, DNS cache clearing, Winsock reset, and network snapshot restore.
- Does not modify BIOS/firmware serials, disk serials, motherboard UUIDs, Windows activation identifiers, or anti-cheat / ban identifiers. It is not a protected-HWID bypass tool.
- Restore covers the IPv4 mode/address, default gateway, and DNS values captured in the snapshot. It does not preserve every advanced adapter property, VPN route, proxy, or all IPv6 settings.

## Requirements
- Windows 10 22H2 or later, 64-bit, or Windows 11 64-bit.
- Python 3.11+ for running from source.
- Run as Administrator for network-changing actions. Read-only diagnostics do not require elevation.

## Run from source
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Build the EXE locally
Run `build_windows.bat` on a Windows machine. Output: `dist\FROST-SPOOFER.exe`.

## GitHub Actions build and release
Push to `frost-spoofer-branding-fix` or manually run the **Build FROST SPOOFER for Windows** workflow. The workflow:
1. Installs the pinned project dependencies.
2. Generates the Windows ICO from the source SVG.
3. Runs source import and network-core unit tests.
4. Builds a single-file Windows x64 EXE.
5. Runs a packaged smoke test that imports the modules, loads the icon/logo, and constructs the real Qt window without performing system changes.
6. Uploads the EXE as a workflow artifact and publishes a GitHub pre-release only if every preceding step passes.

A green workflow and smoke test do not replace testing on physical Windows 10/11 computers. Network-changing operations should first be tested on a spare/test machine with a recovery path.
