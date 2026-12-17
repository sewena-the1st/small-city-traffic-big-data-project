# Windows-host-Linux-containers resource evidence

| Resource | Observed |
| --- | --- |
| Host CPU | 16 logical processors, 3100 MHz reported maximum |
| Host RAM | 16,987,074,560 bytes physical (15.82 GiB), 5,703,760 KiB free at sampling (5.44 GiB) |
| Repository drive | C: NTFS, 510,773,235,712 bytes capacity (475.69 GiB), 113,655,943,168 bytes free (105.85 GiB) |
| Secondary drive | D: NTFS, 801,718,341,632 bytes free. Reservation for this project UNKNOWN |
| Docker engine | 16 CPUs, 8,231,190,528 bytes RAM (7.67 GiB), overlayfs |
| Docker storage before smoke | One image at 36.94 kB, zero containers, local volumes and build cache |

**CONDITIONALLY READY for staged execution.** Run storage and ingestion, then Spark batch, then Kafka/Flink replay, then visualisation and evidence. Keep required storage running between stages. Meter images, HDFS replication, Kafka retention, Flink checkpoints, Spark shuffle, Parquet and logs. Full-scale TLC data size, peak scratch and available Docker backing storage remain unmeasured.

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
```

