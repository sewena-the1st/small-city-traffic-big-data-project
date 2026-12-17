# Phase 1 command status for the Ubuntu WSL 2 workflow

Verified from the ordinary Windows account on 2026-12-14. PowerShell expressions and cmdlets have no native process exit. Shell commands with an EXIT value below were run. Personal path components and Docker daemon identifiers are omitted.

```text
COMMAND Windows $PSVersionTable

Name                           Value                                                                                   
----                           -----                                                                                   
PSVersion                      5.1.26100.9818                                                                          
PSEdition                      Desktop                                                                                 
PSCompatibleVersions           {1.0, 2.0, 3.0, 4.0...}                                                                 
BuildVersion                   10.0.26100.9818                                                                         
CLRVersion                     4.0.30319.42000                                                                         
WSManStackVersion              3.0                                                                                     
PSRemotingProtocolVersion      2.3                                                                                     
SerializationVersion           1.1.0.1                                                                                 



COMMAND Windows Get-Location
C:\Users\<windows-user>\OneDrive\Desktop\bigdata-final-project
{"WindowsProductName":"Windows 10 Pro","WindowsVersion":"2009","OsBuildNumber":"26300","OsArchitecture":"64-bit"}
COMMAND Windows wsl --status
Default Distribution: docker-desktop

Default Version: 2


EXIT 0
COMMAND Windows wsl -l -v
  NAME              STATE           VERSION

* docker-desktop    Stopped         2

  Ubuntu            Stopped         2


EXIT 0
COMMAND Windows wsl --version
WSL version: 3.0.5.0

Kernel version: 6.18.58.1-1

WSLg version: 1.0.79

MSRDC version: 1.2.7391

Direct3D version: 1.611.1-81528511

DXCore version: 10.0.26100.1-240331-1435.ge-release

Windows version: 10.0.26300.9974


EXIT 0
COMMAND Windows docker version
Client: Docker Engine - Community
 Version:           29.10.1
 API version:       1.57
 Go version:        go1.27.4
 Git commit:        c48360f
 Built:             Tue Nov 24 19:49:13 2026
 OS/Arch:           windows/amd64
 Context:           desktop-linux

Server: Docker Desktop 4.102.0 (247973)
 Engine:
  Version:          29.10.1
  API version:      1.57 (minimum version 1.40)
  Go version:       go1.27.4
  Git commit:       54cd494
  Built:            Tue Nov 24 19:44:43 2026
  OS/Arch:          linux/amd64
  Experimental:     false
 containerd:
  Version:          v2.4.2
  GitCommit:        b7a25261e029d68978bbf290df0a62fc819b3c51
 runc:
  Version:          1.5.3
  GitCommit:        v1.5.3-0-g46365c62
 docker-init:
  Version:          0.19.0
  GitCommit:        de40ad0
EXIT 0
COMMAND Windows docker compose version
Docker Compose version v5.8.1
EXIT 0
COMMAND Windows docker context show
desktop-linux
EXIT 0
COMMAND Windows docker info --format '{{json .}}'
{"NCPU":16,"MemTotal":8231190528,"OSType":"linux","OperatingSystem":"Docker Desktop","ServerVersion":"29.10.1","Architecture":"x86_64","Driver":"overlayfs"}
EXIT 0
COMMAND Windows docker system df

TYPE            TOTAL     ACTIVE    SIZE      RECLAIMABLE
Images          1         0         36.94kB   25.87kB (70%)
Containers      0         0         0B        0B
Local Volumes   0         0         0B        0B
Build Cache     0         0         0B        0B
EXIT 0
COMMAND Windows git --version
git version 2.56.1.windows.2
EXIT 0
COMMAND Windows git rev-parse --show-toplevel
fatal: not a git repository (or any of the parent directories): .git
EXIT 128
COMMAND Windows git status --short
fatal: not a git repository (or any of the parent directories): .git
EXIT 128
COMMAND Windows git branch --show-current
fatal: not a git repository (or any of the parent directories): .git
EXIT 128
COMMAND Windows git rev-parse --is-inside-work-tree
fatal: not a git repository (or any of the parent directories): .git
EXIT 128
COMMAND Windows py -3.12 --version
Python 3.12.10
EXIT 0
COMMAND Windows host resource measurements (CIM and DriveInfo)
{"LogicalCpu":16,"RamBytes":16987074560,"FreeRamKiB":2717608,"Filesystem":"NTFS","Capacity":510773235712,"Free":112040206336,"WorkspaceFiles":25,"WorkspaceBytes":113943,"GitMarker":false}
COMMAND Windows wsl --list --running --quiet
docker-desktop
EXIT 0
Ubuntu checks not launched: Ubuntu is not listed as running, and the brief requires leaving its runtime state unchanged.

COMMAND Windows py -3.12 -c executable, version and architecture
C:\Users\<windows-user>\AppData\Local\Programs\Python\Python312\python.exe
3.12.10
AMD64 64
EXIT 0

```

## Ubuntu commands pending

N/A indicates that no process was launched. WSL listed Ubuntu as stopped and the run preserved its state.

| Ubuntu command | Exit | Outcome |
| --- | --- | --- |
| `cat /etc/os-release` | N/A | Ubuntu stopped, command not launched |
| `uname -a` | N/A | Ubuntu stopped, command not launched |
| `uname -m` | N/A | Ubuntu stopped, command not launched |
| `nproc` | N/A | Ubuntu stopped, command not launched |
| `free -h` | N/A | Ubuntu stopped, command not launched |
| `df -h .` | N/A | Ubuntu stopped, command not launched |
| `df -T .` | N/A | Ubuntu stopped, command not launched |
| `df -h ~` | N/A | Ubuntu stopped, command not launched |
| `df -T ~` | N/A | Ubuntu stopped, command not launched |
| `pwd` | N/A | Ubuntu stopped, command not launched |
| `stat -c %a .` | N/A | Ubuntu stopped, command not launched |
| `python3 --version` | N/A | Ubuntu stopped, command not launched |
| `python3 -c 'import sys; print(sys.executable); print(sys.version)'` | N/A | Ubuntu stopped, command not launched |
| `Python interpreter architecture` | N/A | Ubuntu stopped, command not launched |
| `git --version` | N/A | Ubuntu stopped, command not launched |
| `git rev-parse --show-toplevel` | N/A | Ubuntu stopped, command not launched |
| `git status --short` | N/A | Ubuntu stopped, command not launched |
| `git branch --show-current` | N/A | Ubuntu stopped, command not launched |
| `git rev-parse --is-inside-work-tree` | N/A | Ubuntu stopped, command not launched |
| `docker version` | N/A | Ubuntu stopped, command not launched |
| `docker compose version` | N/A | Ubuntu stopped, command not launched |
| `docker context show` | N/A | Ubuntu stopped, command not launched |
| `docker info --format '{{json .}}'` | N/A | Ubuntu stopped, command not launched |
| `docker run --rm hello-world` | N/A | Ubuntu stopped, command not launched |

