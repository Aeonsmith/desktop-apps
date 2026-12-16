# ArtemisGag - Ethernet Connection Reminder

A lightweight, native Windows utility and scheduled task that checks active network adapters at Windows logon and displays a clear reminder dialog confirming whether you are connected via Ethernet or Wi-Fi.

---

## 📁 Repository & File Structure

| File | Path | Description |
| :--- | :--- | :--- |
| **Standalone Executable** | `C:\Users\ole_a\Desktop\ArtemisGag.exe` | Compiled WinForms executable with embedded custom icon. |
| **C# Source Code** | `C:\Users\ole_a\Scripts\ArtemisGag.cs` | Native C# source compiled via `csc.exe`. |
| **PowerShell Script** | `C:\Users\ole_a\Scripts\ArtemisGag.ps1` | Equivalent PowerShell implementation. |
| **Icon Asset** | `C:\Users\ole_a\Scripts\ArtemisGag.ico` | High-res 256x256 custom Ethernet & status badge icon. |
| **Release Archive** | `C:\Users\ole_a\Scripts\ArtemisGag-v1.0.0-Archive.zip` | Packaged release bundle. |

---

## ⚙️ Features

- **Network Detection**: Enumerates active adapters (`OperationalStatus.Up`) ignoring loopbacks and tunnels.
- **Ethernet vs. Wi-Fi Classification**: Identifies wired 802.3 Ethernet vs. 802.11 Wi-Fi.
- **Telemetry Readout**: Reports network interface name, link speed (Mbps/Gbps), and assigned IPv4 addresses.
- **Logon Automation**: Starts silently at logon with a 10-second startup delay.
- **No Console Window**: Compiles as a `/target:winexe` application for a native experience.

---

## 🔨 Building from Source

To recompile `ArtemisGag.exe` from `ArtemisGag.cs` and `ArtemisGag.ico`:

```powershell
$csc = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$src = "$HOME\Scripts\ArtemisGag.cs"
$ico = "$HOME\Scripts\ArtemisGag.ico"
$out = "$HOME\Desktop\ArtemisGag.exe"

& $csc /target:winexe /out:"$out" /win32icon:"$ico" /reference:System.Windows.Forms.dll /reference:System.Drawing.dll "$src"
```

---

## 🚀 Automated Task Scheduler Setup

To register or update the logon task:

```powershell
$exePath = "$HOME\Desktop\ArtemisGag.exe"

$action = New-ScheduledTaskAction -Execute $exePath
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$trigger.Delay = 'PT10S'

$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask `
    -TaskName "ArtemisGag" `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Description "ArtemisGag: Ethernet connection reminder at login." `
    -Force
```

---

## 🛠️ Management Commands

### Test Execution
```powershell
Start-ScheduledTask -TaskName "ArtemisGag"
```

### Check Task Info
```powershell
Get-ScheduledTask -TaskName "ArtemisGag" | Get-ScheduledTaskInfo
```

### Remove Task
```powershell
Unregister-ScheduledTask -TaskName "ArtemisGag" -Confirm:$false
```
