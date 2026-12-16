import ctypes, json, os, subprocess, sys
from datetime import datetime
from pathlib import Path

APP_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "CUSTOM-Frost"
BACKUP_DIR = APP_DIR / "backups"
LOG_DIR = APP_DIR / "logs"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

def is_admin():
    try: return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception: return False

def ps(script, timeout=30):
    if os.name != "nt":
        raise RuntimeError("Эта операция доступна только в Windows.")
    p = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
        capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace"
    )
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout or "PowerShell завершился с ошибкой").strip())
    return p.stdout.strip()

def log(message):
    path = LOG_DIR / (datetime.now().strftime("%Y-%m-%d") + ".log")
    with path.open("a", encoding="utf-8") as f:
        f.write(f"[{datetime.now().isoformat(timespec='seconds')}] {message}\n")

def inventory():
    script = r"""
    $ErrorActionPreference='Stop'
    $adapters = Get-NetAdapter -ErrorAction SilentlyContinue | Select-Object Name, InterfaceDescription, Status, MacAddress, LinkSpeed, ifIndex
    $ip = Get-NetIPConfiguration -ErrorAction SilentlyContinue | Select-Object InterfaceAlias, InterfaceIndex, IPv4Address, IPv4DefaultGateway, DNSServer
    $os = Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber
    $cs = Get-CimInstance Win32_ComputerSystem | Select-Object Manufacturer, Model, TotalPhysicalMemory
    [pscustomobject]@{Adapters=$adapters; IP=$ip; OS=$os; Computer=$cs} | ConvertTo-Json -Depth 6 -Compress
    """
    raw = ps(script)
    data = json.loads(raw) if raw else {}
    if data.get("Adapters") is None:
        data["Adapters"] = []
    elif isinstance(data.get("Adapters"), dict):
        data["Adapters"] = [data["Adapters"]]
    if data.get("IP") is None:
        data["IP"] = []
    elif isinstance(data.get("IP"), dict):
        data["IP"] = [data["IP"]]
    return data

def external_ip():
    # Uses a public IP echo endpoint; failure does not affect system settings.
    import urllib.request
    with urllib.request.urlopen("https://api.ipify.org", timeout=5) as r:
        return r.read(100).decode("ascii", "replace").strip()

def snapshot():
    script = r"""
    $ErrorActionPreference='Stop'
    $rows = foreach ($a in (Get-NetAdapter -Physical | Where-Object Status -ne 'Disabled')) {
      $cfg = Get-NetIPConfiguration -InterfaceIndex $a.ifIndex -ErrorAction SilentlyContinue
      $v4 = Get-NetIPAddress -InterfaceIndex $a.ifIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue |
            Where-Object {$_.IPAddress -notlike '169.254*' -and $_.IPAddress -ne '127.0.0.1'} | Select-Object -First 1
      $dns = (Get-DnsClientServerAddress -InterfaceIndex $a.ifIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue).ServerAddresses
      $dhcp = (Get-NetIPInterface -InterfaceIndex $a.ifIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue).Dhcp
      [pscustomobject]@{
        Name=$a.Name; IfIndex=$a.ifIndex; Dhcp=[string]$dhcp
        IP=if($v4){$v4.IPAddress}else{$null}
        Prefix=if($v4){$v4.PrefixLength}else{$null}
        Gateway=if($cfg.IPv4DefaultGateway){$cfg.IPv4DefaultGateway.NextHop}else{$null}
        DNS=@($dns)
      }
    }
    @($rows) | ConvertTo-Json -Depth 5 -Compress
    """
    raw = ps(script)
    data = json.loads(raw) if raw else []
    if isinstance(data, dict): data = [data]
    path = BACKUP_DIR / f"network-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
    path.write_text(json.dumps({"created": datetime.now().isoformat(), "adapters": data}, indent=2), encoding="utf-8")
    log(f"Создана резервная копия: {path}")
    return path

def flush_dns():
    return ps("Clear-DnsClientCache; ipconfig /flushdns | Out-String")

def renew_dhcp():
    return ps("ipconfig /release | Out-String; ipconfig /renew | Out-String", timeout=90)

def set_dns(adapter, servers):
    if not adapter or not servers: raise ValueError("Не выбран адаптер или DNS.")
    # Validate IP literals before interpolating into PowerShell.
    import ipaddress
    clean = [str(ipaddress.ip_address(x.strip())) for x in servers.split(",") if x.strip()]
    if not clean: raise ValueError("Укажите хотя бы один корректный DNS IP.")
    snap = snapshot()
    escaped = adapter.replace("'", "''")
    arr = ",".join("'" + x + "'" for x in clean)
    ps(f"Set-DnsClientServerAddress -InterfaceAlias '{escaped}' -ServerAddresses @({arr})")
    log(f"Изменён DNS адаптера {adapter}; резервная копия: {snap}")
    return snap

def restore_snapshot(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    # Preserve the current state too, so a failed/manual restore has a fresh rollback point.
    rollback_path = snapshot()
    import ipaddress
    commands = ["$ErrorActionPreference='Stop'"]
    for a in data.get("adapters", []):
        name_raw = str(a.get("Name", ""))
        if not name_raw:
            continue
        name = name_raw.replace("'", "''")
        dhcp = str(a.get("Dhcp", "")).lower()
        dns = a.get("DNS") or []

        if dhcp == "enabled":
            commands.append(
                f"Get-NetIPAddress -InterfaceAlias '{name}' -AddressFamily IPv4 -ErrorAction SilentlyContinue "
                f"| Where-Object {{$_.PrefixOrigin -eq 'Manual'}} "
                f"| Remove-NetIPAddress -Confirm:$false -ErrorAction SilentlyContinue"
            )
            commands.append(
                f"Set-NetIPInterface -InterfaceAlias '{name}' -AddressFamily IPv4 -Dhcp Enabled"
            )
        elif a.get("IP") and a.get("Prefix") is not None:
            ip = str(ipaddress.ip_address(a["IP"]))
            prefix = int(a["Prefix"])
            if not 0 <= prefix <= 32:
                raise ValueError("Некорректная маска в резервной копии.")
            gateway = a.get("Gateway")
            if gateway:
                gateway = str(ipaddress.ip_address(gateway))
            commands.append(
                f"Get-NetIPAddress -InterfaceAlias '{name}' -AddressFamily IPv4 -ErrorAction SilentlyContinue "
                f"| Where-Object {{$_.PrefixOrigin -eq 'Manual'}} "
                f"| Remove-NetIPAddress -Confirm:$false -ErrorAction SilentlyContinue"
            )
            commands.append(
                f"Set-NetIPInterface -InterfaceAlias '{name}' -AddressFamily IPv4 -Dhcp Disabled"
            )
            gw_arg = f" -DefaultGateway '{gateway}'" if gateway else ""
            commands.append(
                f"New-NetIPAddress -InterfaceAlias '{name}' -AddressFamily IPv4 "
                f"-IPAddress '{ip}' -PrefixLength {prefix}{gw_arg} -ErrorAction Stop"
            )

        if dns:
            valid_dns = [str(ipaddress.ip_address(x)) for x in dns]
            arr = ",".join("'" + x + "'" for x in valid_dns)
            commands.append(
                f"Set-DnsClientServerAddress -InterfaceAlias '{name}' -ServerAddresses @({arr})"
            )
        else:
            commands.append(
                f"Set-DnsClientServerAddress -InterfaceAlias '{name}' -ResetServerAddresses"
            )

    if len(commands) == 1:
        raise ValueError("В резервной копии нет восстанавливаемых настроек.")
    ps("; ".join(commands), timeout=120)
    log(f"Восстановлены настройки из {path}; текущая конфигурация перед откатом сохранена: {rollback_path}")
    return (
        "Восстановление завершено. Текущие параметры перед восстановлением также сохранены "
        f"в резервную копию: {rollback_path}. Проверьте подключение к сети."
    )

def reset_winsock():
    ps("netsh winsock reset")
    log("Выполнен сброс Winsock; требуется перезагрузка.")
    return "Winsock сброшен. Для завершения операции требуется перезагрузка Windows."

def reboot():
    ps("shutdown.exe /r /t 15 /c 'CUSTOM Frost: завершение системной операции'")
