# Phase 1 command status

Recheck on 2026-12-14. N/A indicates a PowerShell expression or an executable that could not be launched. The ordinary-account retry ran outside the workspace sandbox, without administrator elevation.

| Surface | Command | Exit | Result |
| --- | --- | --- | --- |
| Windows | `$PSVersionTable`, `Get-Location` | N/A | Cmdlet results available, PowerShell 5.1.26100.9818, C: filesystem |
| Windows | `wsl --status` | -1, then 0 | Sandbox `Wsl/E_ACCESSDENIED`. Ordinary account reports default distribution `docker-desktop`, default mode 2 |
| Windows | `wsl -l -v` | -1, then 0 | Sandbox `Wsl/E_ACCESSDENIED`. Ordinary account lists Ubuntu Running, version 2, and docker-desktop Stopped, version 2 at listing time |
| Windows | `wsl --version` | 0 | WSL 3.0.5.0, kernel 6.18.58.1-1, Windows 10.0.26300.9974 |
| Windows | `docker version` | 1, then 0 | Sandbox pipe access denied. Ordinary account shows client and server 29.10.1, Docker Desktop 4.102.0 |
| Windows | `docker compose version` | 0, then 0 | v5.8.1. Sandbox config access warning |
| Windows | `docker context show` | 0 | desktop-linux |
| Windows | `docker info --format '{{.ID}}'` | -1 | Identity unavailable from this probe. Same-engine proof remains open |
| Windows | `docker info --format '{{json .}}'` | 0 | Docker Desktop, Linux x86_64, 16 CPUs, 8,231,190,528 bytes memory, overlayfs |
| Windows | `docker system df --format '{{.Type}} {{.Size}}'` | 0 | Images, containers, local volumes and build cache each 0B before smoke attempt |
| Windows | `git --version` and four working-tree commands | N/A | Git command missing on PATH. Working-tree commands evaluated in Ubuntu |
| Windows | `node -p "require('os').totalmem()"`, `node -p "require('os').cpus().length"` | 0 each | 16,987,074,560 bytes and 16 logical processors |
| Windows | `[IO.DriveInfo]`, `Get-ChildItem -File -Recurse -Force`, `Measure-Object -Property Length -Sum`, `Test-Path -LiteralPath '.git'` | N/A | NTFS 510,773,235,712 total bytes, 115,172,544,512 available bytes, 11 files totalling 70,390 bytes before refresh, no root Git marker |
| Ubuntu | `cat /etc/os-release` | 0 | Ubuntu 26.04.1 LTS (Resolute Raccoon) |
| Ubuntu | `uname -a` | 0 | Linux 6.18.58.1-microsoft-standard-WSL2 x86_64, hostname omitted |
| Ubuntu | `uname -m` | 0 | x86_64 |
| Ubuntu | `free -h` | 0 | 7.7 GiB RAM, 6.9 GiB available, 2.0 GiB swap |
| Ubuntu | `df -h .` | 0 | /mnt/c 476G total, 108G available |
| Ubuntu | `df -T .` | 0 | 9p, 498,801,988 total and 112,472,220 available 1K blocks |
| Ubuntu | `df -h ~`, `df -T ~` | 0 each | ext4, 1007G total and 955G available in guest |
| Ubuntu | `nproc`, `pwd`, `stat -c "%a %F" .`, `test -w .` | 0 observed for CPU and combined path check | 16 CPUs, C: mount, mode 777, writable according to access check |
| Ubuntu | `python3 --version` | 0 | Python 3.14.4 |
| Ubuntu | `python3 -c 'import sys; print(sys.executable); print(sys.version)'` | 0 | /usr/bin/python3, 3.14.4 |
| Ubuntu | `python3 -c 'import platform,struct; print(platform.machine(),struct.calcsize("P")*8)'` | 0 | x86_64, 64-bit |
| Ubuntu | `command -v python3.11`, `command -v python3.12` | 1 each | Neither on PATH |
| Ubuntu | `git --version` | 0 | Git 2.53.0 |
| Ubuntu | `git rev-parse --show-toplevel` | 128 | Not a Git repository |
| Ubuntu | `git status --short` | 128 | Not a Git repository |
| Ubuntu | `git branch --show-current` | 128 | Not a Git repository |
| Ubuntu | `git rev-parse --is-inside-work-tree` | 128 | Not a Git repository |
| Ubuntu | `docker version` | 1 | Windows client details, then Docker Desktop WSL integration error, no server section |
| Ubuntu | `docker compose version` | 0 | v5.8.1 |
| Ubuntu | `docker context show` | 0 | desktop-linux |
| Ubuntu | `docker info --format '{{json .}}'` | 0 | Integration error on stderr and zero or empty engine fields, failed verification |
| Ubuntu | `docker run --rm hello-world` | 1 | Integration error, no image pull started and no completion message |

The Ubuntu diagnostic shell ran as an ordinary user. Native command exits above take precedence over the diagnostic wrapper's exit code. Windows Git was unavailable, so the four requested read-only Git checks were run from Ubuntu in the same workspace, with optional locking disabled for status.

