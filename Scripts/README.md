# ArtemisGag - Ethernet Connection Reminder

A lightweight PowerShell utility and scheduled task that checks active network adapters at Windows logon and displays a clear reminder popup confirming whether you are connected via Ethernet or Wi-Fi.

---

## Files

- **Script Location**: `C:\Users\ole_a\Scripts\ArtemisGag.ps1`
- **Documentation**: `C:\Users\ole_a\Scripts\README.md`

---

## Features

- Detects all network adapters currently in an `Up` status.
- Differentiates between wired Ethernet (802.3) and Wi-Fi / wireless connections.
- Extracts adapter names, link speeds, and assigned IPv4 addresses.
- Displays a native top-level Windows dialog box upon login.
- Includes a 10-second task delay and a 3-second script buffer to allow network interfaces time to initialize after boot/logon.

---

## Automated Task Setup

To register or re-register the scheduled task in Windows Task Scheduler, run the following command in PowerShell (`pwsh`):

```powershell
$scriptPath = "$HOME\Scripts\ArtemisGag.ps1"
$psPath = "C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe"

$action = New-ScheduledTaskAction `
    -Execute $psPath `
    -Argument "-WindowStyle Hidden -ExecutionPolicy Bypass -File `"$scriptPath`""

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

## Manual Task Scheduler Configuration (GUI)

1. Open **Task Scheduler** (`Win + R` -> `taskschd.msc`).
2. Click **Create Task...** in the right panel.
3. **General**:
   - Name: `ArtemisGag`
   - Select *Run only when user is logged on*.
4. **Triggers**:
   - Click **New...** -> Select *At log on*.
   - Check *Delay task for* -> `10 seconds`.
5. **Actions**:
   - Click **New...** -> Select *Start a program*.
   - Program/script: `C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe`
   - Add arguments: `-WindowStyle Hidden -ExecutionPolicy Bypass -File "C:\Users\ole_a\Scripts\ArtemisGag.ps1"`
6. **Conditions**:
   - Uncheck *Start the task only if the computer is on AC power*.
7. Click **OK** to save.

---

## Useful Commands

### Test Execution
```powershell
Start-ScheduledTask -TaskName "ArtemisGag"
```

### Check Status
```powershell
Get-ScheduledTask -TaskName "ArtemisGag" | Get-ScheduledTaskInfo
```

### Remove Task
```powershell
Unregister-ScheduledTask -TaskName "ArtemisGag" -Confirm:$false
```
