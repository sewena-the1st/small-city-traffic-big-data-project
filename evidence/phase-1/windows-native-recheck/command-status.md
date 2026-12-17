# Windows-native Phase 1 command results

Run date 2026-12-14. POWERSHELL OK records cmdlet success without a native exit. N/A records a process that could not launch. The second Git pass used a process-only PATH refresh and is authoritative for Git availability.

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

COMMAND Workspace path and filesystem
{"Length":53,"Spaces":false,"NonAscii":false,"OneDrive":true,"Filesystem":"NTFS","GitMarker":false}
POWERSHELL OK

COMMAND wsl --status
Default Distribution: docker-desktop

Default Version: 2


EXIT 0

COMMAND wsl -l -v
  NAME              STATE           VERSION

* docker-desktop    Stopped         2

  Ubuntu            Stopped         2


EXIT 0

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

COMMAND docker info --format '{{json .}}'
{"NCPU":16,"MemTotal":8231190528,"OSType":"linux","Architecture":"x86_64","OperatingSystem":"Docker Desktop","ServerVersion":"29.10.1","Driver":"overlayfs"}
EXIT 0

COMMAND docker info --format '{{.OSType}}'
linux
EXIT 0

COMMAND py --version
Python 3.15.3
EXIT 0

COMMAND py -0p
 -V:3.15 *        C:\Users\<windows-user>\AppData\Local\Programs\Python\Python315\python.exe
 -V:3.13          C:\Users\<windows-user>\AppData\Local\Programs\Python\Python313\python.exe
EXIT 0

COMMAND py -3.12 --version
No suitable Python runtime found
EXIT 103

COMMAND py -3.11 --version
No suitable Python runtime found
EXIT 103

COMMAND python --version
Python 3.13.5
EXIT 0

COMMAND where.exe python
C:\Users\<windows-user>\AppData\Local\Programs\Python\Python313\python.exe
C:\Users\<windows-user>\AppData\Local\Microsoft\WindowsApps\python.exe
EXIT 0

COMMAND where.exe py
C:\Users\<windows-user>\AppData\Local\Programs\Python\Launcher\py.exe
EXIT 0

COMMAND git --version
EXIT N/A: not on PATH

COMMAND git rev-parse --show-toplevel
EXIT N/A: not on PATH

COMMAND git status --short
EXIT N/A: not on PATH

COMMAND git branch --show-current
EXIT N/A: not on PATH

COMMAND git rev-parse --is-inside-work-tree
EXIT N/A: not on PATH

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
           5825224               16588940
POWERSHELL OK

COMMAND Get-PSDrive -PSProvider FileSystem
Name         Used         Free
----         ----         ----
C    394016501760 116756733952
D    198467969024 801718341632
POWERSHELL OK

COMMAND Get-Volume | Select-Object DriveLetter,FileSystem,Size,SizeRemaining
DriveLetter FileSystem          Size SizeRemaining
----------- ----------          ---- -------------
          D NTFS       1000186310656  801718341632
          C NTFS        510773235712  116754345984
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

Follow-up Git checks after process-only PATH refresh:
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

Follow-up py -3.12 --version:
No suitable Python runtime found
EXIT 103
```

The probe found Git at a standard installation and on the stored machine PATH. Python 3.12 was absent from the checked standard paths and registration locations. No repository marker was found in this workspace, its ancestors or descendants. No nearby Git root matched the project name patterns reviewed. These are observations about the accessible workspace and shell.
