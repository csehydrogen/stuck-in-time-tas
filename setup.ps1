#requires -Version 5.1
<#
.SYNOPSIS
Build the Windows x64 TAS and install its dependencies inside this checkout.
.EXAMPLE
.\setup.ps1
.EXAMPLE
.\setup.ps1 -PythonPath 'D:\Python313\python.exe'
#>
[CmdletBinding()]
param([string] $PythonPath)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
if ([Environment]::OSVersion.Platform -ne 'Win32NT' -or -not [Environment]::Is64BitOperatingSystem) {
    throw 'This build targets x64 Windows.'
}
$work = Join-Path $PSScriptRoot 'work'
$deps = Join-Path $work 'recordlab_deps'
$venv = Join-Path $deps 'venv'
$python = Join-Path $venv 'Scripts\python.exe'
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path -LiteralPath $compiler -PathType Leaf)) {
    throw "Missing the Windows .NET Framework x64 C# compiler at $compiler"
}

function Invoke-TasTool([string] $Exe, [string[]] $Options) {
    & $Exe @Options
    if ($LASTEXITCODE -ne 0) { throw "$Exe exited with code $LASTEXITCODE." }
}

function Confirm-TasHash([string] $Path, [string] $Digest) {
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Digest) {
        throw "SHA-256 verification failed for $Path"
    }
}

function Get-TasDependency([string] $Uri, [string] $Path, [string] $Digest) {
    if (Test-Path -LiteralPath $Path -PathType Leaf) {
        Confirm-TasHash $Path $Digest
        return
    }
    $partial = "$Path.partial"
    Invoke-WebRequest -UseBasicParsing -Uri $Uri -OutFile $partial -TimeoutSec 120
    Confirm-TasHash $partial $Digest
    Move-Item -LiteralPath $partial -Destination $Path
}

$tmp = Join-Path $deps 'tmp'
$live = Join-Path $deps 'livesplit'
$ffdir = Join-Path $deps 'imageio_ffmpeg\binaries'
foreach ($dir in @($tmp, $live, $ffdir)) {
    [void][System.IO.Directory]::CreateDirectory($dir)
}
$oldTemp = $env:TEMP
$oldTmp = $env:TMP
try {
    $env:TEMP = $tmp
    $env:TMP = $tmp
    Write-Host 'Preparing the project-local Python environment...'
    $check = "import sys,sysconfig; assert sys.implementation.name=='cpython' and sys.version_info[:2]==(3,13) and sysconfig.get_platform()=='win-amd64' and not sysconfig.get_config_var('Py_GIL_DISABLED'), 'Use standard CPython 3.13 x64 for Windows.'"
    if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
        $prefix = @()
        if (-not $PythonPath) {
            $PythonPath = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
            if (-not (Test-Path -LiteralPath $PythonPath -PathType Leaf)) {
                $launcher = Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue
                if ($launcher) {
                    $PythonPath = $launcher.Source
                    $prefix = @('-3.13')
                } else {
                    $PythonPath = 'python.exe'
                }
            }
        }
        Invoke-TasTool $PythonPath ($prefix + @('-I', '-B', '-c', $check))
        Invoke-TasTool $PythonPath ($prefix + @('-I', '-B', '-m', 'venv', $venv))
    }
    Invoke-TasTool $python @('-I', '-B', '-c', "$check; assert sys.prefix!=sys.base_prefix, 'Expected a local venv.'")
    Invoke-TasTool $python @('-I', '-B', '-m', 'pip', '--isolated', '--disable-pip-version-check',
        '--no-input', '--no-cache-dir', 'install', '--only-binary=:all:', '--require-hashes',
        '--no-deps', '--no-compile', '--index-url', 'https://pypi.org/simple',
        '-r', (Join-Path $PSScriptRoot 'requirements.txt'))

    # Keep the recorder's conventional binary location, independent of PATH.
    $ffname = 'ffmpeg-win-x86_64-v9.0.2.exe'
    $ffsource = Join-Path $venv "Lib\site-packages\imageio_ffmpeg\binaries\$ffname"
    $ff = Join-Path $ffdir $ffname
    $ffhash = '3256173F3F8BFFD7DF12227C68ADF68025EDB1832273A9530688A7BB1ED8EDEC'
    Confirm-TasHash $ffsource $ffhash
    if (-not (Test-Path -LiteralPath $ff)) { Copy-Item -LiteralPath $ffsource -Destination $ff }
    Confirm-TasHash $ff $ffhash
    if (@(Get-ChildItem -LiteralPath $ffdir -Filter 'ffmpeg-*.exe' -File).Count -ne 1) {
        throw "Multiple FFmpeg executables found in $ffdir. Keep only $ffname."
    }

    Write-Host 'Verifying the official LiveSplit Core 0.13.0 Windows x64 release...'
    $archive = Join-Path $deps 'livesplit-core-v0.13.0-x86_64-pc-windows-msvc.zip'
    $dll = Join-Path $live 'livesplit_core.dll'
    $dllHash = '8647570EABE4C91EB9D29ED4DFD6F028FD72FE1FD6C5220CB9F8F8F44E427FFC'
    Get-TasDependency 'https://github.com/LiveSplit/livesplit-core/releases/download/v0.13.0/livesplit-core-v0.13.0-x86_64-pc-windows-msvc.zip' $archive 'EC5CBD078AFB82F5544E53CF793DAD4D5653E2A375310C9CA8193BB12EBF6173'
    Get-TasDependency 'https://raw.githubusercontent.com/LiveSplit/livesplit-core/v0.13.0/LICENSE-MIT' (Join-Path $live 'LICENSE-MIT') 'BD0165D70B2D18A607ECEF8CBD7D5C201C167FA51A5D7106F3AD9FEEDB589E3D'
    if (-not (Test-Path -LiteralPath $dll)) {
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $zip = [IO.Compression.ZipFile]::OpenRead($archive)
        try {
            $entry = $zip.GetEntry('livesplit_core.dll')
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $dll)
        } finally { $zip.Dispose() }
    }
    Confirm-TasHash $dll $dllHash

    Write-Host 'Building the WASAPI process recorder and Windows launcher...'
    $flags = @('/nologo', '/codepage:65001', '/platform:x64', '/optimize+')
    Invoke-TasTool $compiler ($flags + @('/target:exe', "/out:$work\recorder\ProcessAudio.exe",
        "$work\recorder\ProcessAudio.cs"))
    Invoke-TasTool $compiler ($flags + @('/target:winexe', '/r:System.Windows.Forms.dll',
        '/r:System.Drawing.dll', "/out:$work\Stuck-in-Time-TAS.exe", "$work\TASConsole.cs"))

    # Exercise imports and the native library only. No screen, audio or game access.
    Invoke-TasTool $python @('-I', '-B', '-c', "import ctypes,sys,numpy,PIL,imageio_ffmpeg; assert ctypes.CDLL(sys.argv[1]).Run_new", $dll)
    Write-Host "Build complete. Launcher: $work\Stuck-in-Time-TAS.exe"
} finally {
    $env:TEMP = $oldTemp
    $env:TMP = $oldTmp
}
