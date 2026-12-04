$base = Split-Path $PSScriptRoot -Parent
$inputFolder = Join-Path $base "INPUT"
$outputFolder = Join-Path $base "OUTPUT"

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Host.UI.RawUI.WindowTitle = "BG nukeR v1.1.0"

Clear-Host

$esc = [char]27
$lime = "$esc[38;2;191;255;0m"
$dim = "$esc[38;2;140;160;140m"
$reset = "$esc[0m"

$banner = @'

  ██████╗  ██████╗███╗  ██╗██╗   ██╗██╗  ██╗███████╗██████╗
  ██╔══██╗██╔════╝████╗ ██║██║   ██║██║ ██╔╝██╔════╝██╔══██╗
  ██████╔╝██║ ███╗██╔██╗██║██║   ██║█████╔╝ █████╗  ██████╔╝
  ██╔══██╗██║ ╚██║██║╚████║██║   ██║██╔═██╗ ██╔══╝  ██╔═██║
  ██████╔╝╚██████║██║ ╚███║╚██████╔╝██║ ╚██╗███████╗██║ ╚██╗
  ╚═════╝  ╚═════╝╚═╝  ╚══╝ ╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝

'@

Write-Host "$lime$banner$reset"
Write-Host "$lime          DROP. NUKE. NORMALIZE.$reset"
Write-Host "$dim     [ CUDA ACCELERATED ] [ V1.1.0 ]$reset"
Write-Host ""

# Prevent duplicate launcher instances

$mutex = New-Object System.Threading.Mutex(
    $false, "Local\BGnukeR_Launcher"
)

if (-not $mutex.WaitOne(0)) {
    Write-Host "BG nukeR is already running."
    $mutex.Dispose()
    exit
}

try {

    $shell = New-Object -ComObject Shell.Application
    $keys = New-Object -ComObject WScript.Shell

    $window = $shell.Windows() | Where-Object {
        $_.Document.Folder.Self.Path -eq $inputFolder
    } | Select-Object -First 1

    # Open INPUT only if it is not already open

    if (-not $window) {

        Start-Process explorer.exe -ArgumentList "`"$inputFolder`""

        for ($i = 0; $i -lt 30; $i++) {

            $window = $shell.Windows() | Where-Object {
                $_.Document.Folder.Self.Path -eq $inputFolder
            } | Select-Object -First 1

            if ($window) { break }

            Start-Sleep -Milliseconds 500
        }
    }

    if ($window) {

        $hwnd = $window.HWND

        $tabs = @($shell.Windows() | Where-Object {
            $_.HWND -eq $hwnd
        })

        $outputTab = $tabs | Where-Object {
            $_.Document.Folder.Self.Path -eq $outputFolder
        }

        # Create OUTPUT tab only if missing

        if (-not $outputTab) {

            $count = $tabs.Count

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
    }

    Set-Location $base

    py -3.13 "$base\ENGINE\nuker.py" --no-explorer

}
finally {

    $mutex.ReleaseMutex()
    $mutex.Dispose()

}
