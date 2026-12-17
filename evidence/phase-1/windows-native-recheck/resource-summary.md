# Windows-native Phase 1 resource recheck

| Measurement | Observed value |
| --- | --- |
| Host CPU | 16 logical processors, reported maximum 3100 MHz |
| Host RAM | 16,987,074,560 bytes physical (15.82 GiB), 5,825,224 KiB free at sampling (5.56 GiB) |
| Workspace volume | C: NTFS, 510,773,235,712 bytes total, 116,754,345,984 bytes free (108.74 GiB) |
| Secondary volume | D: NTFS, 801,718,341,632 bytes free. Project allocation UNKNOWN |
| Docker allocation | 16 logical CPUs, 8,231,190,528 bytes memory (7.67 GiB), overlayfs |
| Docker storage | 1 cached smoke image at 36.94 kB before smoke. Containers, local volumes and build cache 0B |

**CONDITIONALLY READY for staged execution.** Run storage and ingestion, Spark batch, Kafka/Flink replay, then visualisation and evidence, keeping required storage available. Measure actual volume growth and peak memory before committing to the million-record workload. Docker virtual disk capacity and reservable backing space remain unverified.

```text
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
```
