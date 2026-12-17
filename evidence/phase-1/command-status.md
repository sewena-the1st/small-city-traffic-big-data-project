# Windows-host-Linux-containers command status

Run date 2026-12-14. POWERSHELL OK records successful PowerShell expressions or cmdlets without a native process exit. The stored machine PATH was loaded for this verification process. Personal path components and raw Docker info are omitted.

## Host and runtime checks

```text
COMMAND $PSVersionTable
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
POWERSHELL OK

COMMAND Get-Location
C:\Users\<windows-user>\OneDrive\Desktop\bigdata-final-project
POWERSHELL OK

COMMAND Get-ComputerInfo -Property WindowsProductName,WindowsVersion,OsBuildNumber,OsArchitecture
WindowsProductName WindowsVersion OsBuildNumber OsArchitecture
------------------ -------------- ------------- --------------
Windows 10 Pro     2009           26300         64-bit
POWERSHELL OK

COMMAND Workspace root markers and filesystem
{"Architecture":true,"Requirements":true,"Decisions":true,"Plan":false,"GitMarker":false,"Filesystem":"NTFS","Length":53,"Spaces":false,"NonAscii":false,"OneDrive":true}
POWERSHELL OK

COMMAND docker version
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

COMMAND docker compose version
Docker Compose version v5.8.1
EXIT 0

COMMAND docker context show
desktop-linux
EXIT 0

COMMAND docker info --format '{{.OSType}}'
linux
EXIT 0

COMMAND docker info --format '{{json .}}'
{"NCPU":16,"MemTotal":8231190528,"OSType":"linux","OperatingSystem":"Docker Desktop","ServerVersion":"29.10.1","Architecture":"x86_64","Driver":"overlayfs"}
EXIT 0

COMMAND py -3.12 --version
Python 3.12.10
EXIT 0

COMMAND py -0p
 -V:3.15 *        C:\Users\<windows-user>\AppData\Local\Programs\Python\Python315\python.exe
 -V:3.13          C:\Users\<windows-user>\AppData\Local\Programs\Python\Python313\python.exe
 -V:3.12          C:\Users\<windows-user>\AppData\Local\Programs\Python\Python312\python.exe
EXIT 0

COMMAND git --version
git version 2.56.1.windows.2
EXIT 0

COMMAND git rev-parse --show-toplevel
fatal: not a git repository (or any of the parent directories): .git
EXIT 128

COMMAND git status --short
fatal: not a git repository (or any of the parent directories): .git
EXIT 128

COMMAND git branch --show-current
fatal: not a git repository (or any of the parent directories): .git
EXIT 128

COMMAND git rev-parse --is-inside-work-tree
fatal: not a git repository (or any of the parent directories): .git
EXIT 128

COMMAND Get-CimInstance Win32_Processor | Select-Object NumberOfLogicalProcessors,MaxClockSpeed
NumberOfLogicalProcessors MaxClockSpeed
------------------------- -------------
                       16          3100
POWERSHELL OK

COMMAND Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory
TotalPhysicalMemory
-------------------
        16987074560
POWERSHELL OK

COMMAND Get-CimInstance Win32_OperatingSystem | Select-Object FreePhysicalMemory,TotalVisibleMemorySize
FreePhysicalMemory TotalVisibleMemorySize
------------------ ----------------------
           5703760               16588940
POWERSHELL OK

COMMAND Get-PSDrive -PSProvider FileSystem
Name         Used         Free
----         ----         ----
C    397116702720 113656532992
D    198467969024 801718341632
POWERSHELL OK

COMMAND Get-Volume | Select-Object DriveLetter,FileSystem,Size,SizeRemaining
DriveLetter FileSystem          Size SizeRemaining
----------- ----------          ---- -------------
          D NTFS       1000186310656  801718341632
          C NTFS        510773235712  113655943168
            NTFS          1002434560     159825920
POWERSHELL OK

COMMAND docker system df
TYPE            TOTAL     ACTIVE    SIZE      RECLAIMABLE
Images          1         0         36.94kB   25.87kB (70%)
Containers      0         0         0B        0B
Local Volumes   0         0         0B        0B
Build Cache     0         0         0B        0B
EXIT 0

COMMAND docker run --rm hello-world

Hello from Docker!

EXIT 0
```

## Authorised local Git initialisation and follow-up

A second preflight verified the exact workspace path, the Phase 0 project markers, absence of .git at the workspace root and `git rev-parse --show-toplevel` exit 128 with the repository-not-found diagnostic.

```text
COMMAND git init -b main
Initialized empty Git repository in C:/Users/<windows-user>/OneDrive/Desktop/bigdata-final-project/.git/
EXIT 0
COMMAND git status
On branch main

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	docs/
	evidence/
	progress.md

nothing added to commit but untracked files present (use "git add" to track)
EXIT 0
COMMAND git rev-parse --show-toplevel
C:/Users/<windows-user>/OneDrive/Desktop/bigdata-final-project
EXIT 0
COMMAND git status --short
?? docs/
?? evidence/
?? progress.md
EXIT 0
COMMAND git branch --show-current
main
EXIT 0
COMMAND git rev-parse --is-inside-work-tree
true
EXIT 0
```

