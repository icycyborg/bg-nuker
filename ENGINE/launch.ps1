$base = Split-Path $PSScriptRoot -Parent
$inputFolder = Join-Path $base "INPUT"
$outputFolder = Join-Path $base "OUTPUT"

$Host.UI.RawUI.WindowTitle = "BG nukeR v1.0"
$Host.UI.RawUI.ForegroundColor = "Green"

$shell = New-Object -ComObject Shell.Application
$keys = New-Object -ComObject WScript.Shell

Start-Process explorer.exe -ArgumentList "`"$inputFolder`""

$window = $null

for ($i = 0; $i -lt 30; $i++) {
    $window = $shell.Windows() | Where-Object {
        $_.Document.Folder.Self.Path -eq $inputFolder
    } | Select-Object -First 1

    if ($window) { break }
    Start-Sleep -Milliseconds 500
}

if ($window) {
    $hwnd = $window.HWND

    $count = @($shell.Windows() | Where-Object {
        $_.HWND -eq $hwnd
    }).Count

    if ($keys.AppActivate($window.LocationName)) {
        $keys.SendKeys("^t")

        for ($i = 0; $i -lt 30; $i++) {
            $tabs = @($shell.Windows() | Where-Object {
                $_.HWND -eq $hwnd
            })

            if ($tabs.Count -gt $count) {
                $tabs[-1].Navigate2($outputFolder)
                break
            }

            Start-Sleep -Milliseconds 300
        }
    }
}

Set-Location $base
py -3.13 "$base\ENGINE\nuker.py"