# ==============================================================================
# Program: ArtemisGag.ps1
# Description: Network adapter check & reminder dialog.
# ==============================================================================

Add-Type -AssemblyName System.Windows.Forms

# Wait briefly for network interfaces to initialize on login
Start-Sleep -Seconds 3

# Retrieve active adapters
$activeAdapters = Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Up' }

if (-not $activeAdapters) {
    [System.Windows.Forms.MessageBox]::Show(
        "No active network adapters detected.",
        "ArtemisGag - Network Alert",
        [System.Windows.Forms.MessageBoxButtons]::OK,
        [System.Windows.Forms.MessageBoxIcon]::Warning
    ) | Out-Null
    exit
}

$isEthernet = $false
$adapterDetails = @()

foreach ($adapter in $activeAdapters) {
    $isWired = (
        $adapter.PhysicalMediaType -like "*802.3*" -or 
        $adapter.InterfaceDescription -like "*Ethernet*" -or 
        $adapter.Name -like "*Ethernet*"
    )

    $ipInfo = Get-NetIPAddress -InterfaceIndex $adapter.ifIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue
    $ipv4 = if ($ipInfo) { ($ipInfo.IPAddress -join ", ") } else { "No IPv4 assigned" }

    if ($isWired) {
        $isEthernet = $true
        $adapterDetails += "• Interface: $($adapter.Name)`n  Type: Ethernet (Wired)`n  Link Speed: $($adapter.LinkSpeed)`n  IPv4: $ipv4"
    } else {
        $adapterDetails += "• Interface: $($adapter.Name)`n  Type: Wi-Fi / Wireless`n  Link Speed: $($adapter.LinkSpeed)`n  IPv4: $ipv4"
    }
}

# Construct message content
$message = if ($isEthernet) {
    "REMINDER: You are connected via ETHERNET (not Wi-Fi)!`n`n" + ($adapterDetails -join "`n`n")
} else {
    "WARNING: You are NOT on Ethernet!`n`n" + ($adapterDetails -join "`n`n")
}

$title = "ArtemisGag - Connection Status"
$icon  = if ($isEthernet) { 
    [System.Windows.Forms.MessageBoxIcon]::Information 
} else { 
    [System.Windows.Forms.MessageBoxIcon]::Warning 
}

# Display popup message
[System.Windows.Forms.MessageBox]::Show(
    $message, 
    $title, 
    [System.Windows.Forms.MessageBoxButtons]::OK, 
    $icon
) | Out-Null
