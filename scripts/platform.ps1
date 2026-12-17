if ($args.Count -eq 0) { throw 'A platform command is required.' }
$commandIndex = 0
if ($args[0] -eq '-Command') {
    if ($args.Count -lt 2) { throw 'A platform command is required.' }
    $commandIndex = 1
}
$Command = $args[$commandIndex]
$platformArgs = @($args | Select-Object -Skip ($commandIndex + 1))
$allowed = @('doctor','config','up','ingest','batch','benchmark','replay','stream',
    'test-recovery','publish','verify','dashboard','evidence','stop','audit',
    'storage-up','storage-wait','storage-report','storage-layout','storage-integrity',
    'storage-outage','storage-restart','storage-evidence','profile','catalogue',
    'verify-bronze','audit-ingestion')
if ($Command -notin $allowed) { throw 'Unknown platform command.' }
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv/Scripts/python.exe'
$phases = @{
    up = 'Phase 3 and later'
    batch = 'Phase 7'
    benchmark = 'Phase 8'
    replay = 'Phase 9'
    stream = 'Phase 10'
    'test-recovery' = 'Phase 13'
    publish = 'Phase 11'
    verify = 'Phase 11'
    dashboard = 'Phase 12'
    evidence = 'Phase 14'
    stop = 'Phase 3 and later'
}

function Assert-NativeSuccess([string]$Label, [int]$Code) {
    if ($Code -ne 0) { throw "$Label failed with exit code $Code." }
}

function Invoke-PythonCheck([string]$Mode) {
    if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
        throw 'Project Python is missing. Create the Python 3.12 .venv and install requirements.lock.txt.'
    }
    & $python -m src.config.audit $Mode
    Assert-NativeSuccess "Python configuration $Mode" $LASTEXITCODE
}

function Invoke-ComposeCheck {
    docker compose config --quiet
    Assert-NativeSuccess 'Docker Compose config' $LASTEXITCODE
    $model = docker compose --profile '*' config --format json
    Assert-NativeSuccess 'Docker Compose all-profile config' $LASTEXITCODE
    $model | & $python -m src.config.audit resolved
    Assert-NativeSuccess 'Resolved Compose validation' $LASTEXITCODE
}

if ($phases.ContainsKey($Command)) {
    [Console]::Error.WriteLine("'$Command' is unavailable in Phase 2. Implement and verify it in $($phases[$Command]).")
    exit 2
}

Push-Location -LiteralPath $root
try {
    if ($Command.StartsWith('storage-')) {
        & (Join-Path $PSScriptRoot 'storage.ps1') -Command $Command
        exit 0
    }
    if ($Command -in 'profile','catalogue') {
        $profileArgs = @((Join-Path $PSScriptRoot 'profile_sources.py'))
        if ($Command -eq 'catalogue') { $profileArgs += '--catalogue' }
        if ($platformArgs.Count -eq 2 -and $platformArgs[0] -in '-RunId','--run-id') {
            $profileArgs += @('--run-id', $platformArgs[1])
        } elseif ($platformArgs.Count -eq 1 -and !$platformArgs[0].StartsWith('-')) {
            $profileArgs += @('--run-id', $platformArgs[0])
        } elseif ($platformArgs.Count) { throw 'Invalid profile arguments.' }
        & $python @profileArgs
        exit $LASTEXITCODE
    }
    if ($Command -eq 'ingest') {
        & $python (Join-Path $PSScriptRoot 'ingest_bronze.py') @platformArgs
        exit $LASTEXITCODE
    }
    if ($Command -in 'verify-bronze','audit-ingestion') {
        $verifyArgs = @()
        if ($Command -eq 'audit-ingestion') { $verifyArgs += '--audit' }
        & $python (Join-Path $PSScriptRoot 'verify_bronze.py') @verifyArgs @platformArgs
        exit $LASTEXITCODE
    }
    switch ($Command) {
        'doctor' {
            if ($PSVersionTable.PSEdition -ne 'Desktop' -or
                $PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1) {
                throw 'Use Windows PowerShell 5.1 for this project.'
            }
            foreach ($tool in 'docker', 'py', 'git') { Get-Command $tool -ErrorAction Stop | Out-Null }
            $versions = docker version --format '{{.Client.Version}} {{.Server.Version}}'
            Assert-NativeSuccess 'Docker client and server' $LASTEXITCODE
            if ($versions -notmatch '^\S+\s+\S+$') { throw 'Docker must report client and server versions.' }
            docker compose version
            Assert-NativeSuccess 'Docker Compose' $LASTEXITCODE
            $context = docker context show
            Assert-NativeSuccess 'Docker context' $LASTEXITCODE
            if ($context -ne 'desktop-linux') { throw 'Use the verified desktop-linux Docker context.' }
            $os = docker info --format '{{.OSType}}'
            Assert-NativeSuccess 'Docker information' $LASTEXITCODE
            if ($os -ne 'linux') { throw 'Docker Desktop must use Linux containers.' }
            py -3.12 --version
            Assert-NativeSuccess 'Windows Python 3.12' $LASTEXITCODE
            git --version
            Assert-NativeSuccess 'Git for Windows' $LASTEXITCODE
            $gitRoot = git rev-parse --show-toplevel
            Assert-NativeSuccess 'Git project root' $LASTEXITCODE
            if ([IO.Path]::GetFullPath($gitRoot) -ne [IO.Path]::GetFullPath($root)) {
                throw 'Git root differs from the confirmed project root.'
            }
            Invoke-PythonCheck 'audit'
        }
        'config' {
            Invoke-PythonCheck 'validate'
            Invoke-ComposeCheck
        }
        'audit' {
            Invoke-PythonCheck 'audit'
        }
    }
    Write-Output "Phase 2 $Command verified."
    exit 0
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
} finally {
    Pop-Location
}

