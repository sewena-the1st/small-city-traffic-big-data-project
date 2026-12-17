# Windows-native Phase 1 command status

Run date 2026-12-14. Primary results are from the ordinary Windows account outside the workspace sandbox. N/A means no native process was launched. Cmdlets have PowerShell outcomes rather than native exit codes.

| Command | Exit or outcome | Observed result |
| --- | --- | --- |
| `$PSVersionTable` | PowerShell success | 5.1.26100.9818 Desktop edition |
| `Get-Location` | PowerShell success | Redacted C: workspace under OneDrive |
| `Get-ComputerInfo -Property WindowsProductName,WindowsVersion,OsBuildNumber,OsArchitecture` | PowerShell success | Windows 10 Pro, 2009, build 26300, 64-bit as reported |
| `wsl --status` | 0 | Default docker-desktop, version 2, informational |
| `wsl -l -v` | 0 | docker-desktop Stopped and Ubuntu Running, both version 2 at listing time, informational |
| `docker version` | 0 | Client 29.10.1 and server 29.10.1, Docker Desktop 4.102.0 (247973) |
| `docker compose version` | 0 | v5.8.1 |
| `docker context show` | 0 | desktop-linux |
| `docker info --format '{{json .}}'` | 0 | Docker Desktop Linux x86_64, 16 CPUs, 8,231,190,528 bytes RAM, overlayfs |
| `docker info --format '{{.OSType}}'` | 0 | linux |
| `docker system df` | 0 | Before smoke, 0B each for images, containers, local volumes and build cache |
| `docker run --rm hello-world` | 0 | Image absent locally, pulled Docker Hub image, printed Hello from Docker! |
| `py --version` | 0 | 3.13.5 |
| `py -0p` | 0 | One launcher runtime, 3.13, identified under Local Programs |
| `py -3.12 --version` | 103 | No suitable Python runtime found |
| `py -3.11 --version` | 103 | No suitable Python runtime found |
| `python --version` | 0 | 3.13.5 |
| `where.exe python` | 0 | Python313 executable and WindowsApps alias |
| `where.exe py` | 0 | Python Launcher under Local Programs |
| `git --version` | N/A | CommandNotFoundException, no Git on PowerShell PATH |
| `git rev-parse --show-toplevel` | N/A | Git executable unavailable |
| `git status --short` | N/A | Git executable unavailable |
| `git branch --show-current` | N/A | Git executable unavailable |
| `git rev-parse --is-inside-work-tree` | N/A | Git executable unavailable |
| `Test-Path -LiteralPath '.git'` | PowerShell success | False |
| `Get-CimInstance Win32_Processor \| Select-Object NumberOfLogicalProcessors,MaxClockSpeed` | PowerShell success | 16 logical processors, 3100 MHz maximum |
| `Get-CimInstance Win32_ComputerSystem \| Select-Object TotalPhysicalMemory` | PowerShell success | 16,987,074,560 bytes |
| `Get-CimInstance Win32_OperatingSystem \| Select-Object FreePhysicalMemory,TotalVisibleMemorySize` | PowerShell success | 724,212 KiB free, 16,588,940 KiB visible |
| `Get-PSDrive -PSProvider FileSystem` | PowerShell success | C: 113,409,581,056 bytes free. D: 801,718,341,632 bytes free |
| `Get-Volume \| Select-Object DriveLetter,FileSystem,Size,SizeRemaining` | PowerShell success | C: NTFS 510,773,235,712 total, 113,407,893,504 free. D: NTFS 1,000,186,310,656 total, 801,718,341,632 free |
| `[IO.DriveInfo]` and Windows path checks | PowerShell success | Workspace on C: NTFS, 53 characters, no spaces or non-ASCII characters, under OneDrive |

An earlier sandbox cross-check did not resolve either Python command, returned exit 1 for both `where.exe` searches, and denied the CIM and volume commands with HRESULT 0x80041003. The ordinary-account run returned the usable results above. Tests of four common Git for Windows executable paths found no file. No Git initialization was performed.

