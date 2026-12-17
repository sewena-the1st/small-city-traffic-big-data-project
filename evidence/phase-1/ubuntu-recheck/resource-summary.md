# Phase 1 resource recheck

| Metric | Observed |
| --- | --- |
| Host | x64, 16 logical CPUs, 16,987,074,560 bytes RAM (15.82 GiB) |
| Ubuntu WSL 2 | x86_64, 16 logical CPUs, 7.7 GiB RAM, 6.9 GiB available, 2.0 GiB swap |
| Current workspace | Windows NTFS exposed via WSL 9p at `/mnt/c`. Mode 777, access check writable. 11 files and 70,390 bytes before documentation refresh |
| Windows backing disk | 510,773,235,712 total bytes and 115,172,544,512 available bytes (107.26 GiB) |
| Ubuntu home filesystem | ext4, 1007G total and 955G available according to guest `df -h` |
| Docker Desktop engine visible from Windows | 16 logical CPUs, 8,231,190,528 bytes RAM (7.67 GiB), overlayfs |
| Docker storage usage | Images, containers, local volumes and build cache each 0B before the smoke attempt |

Ubuntu's guest-reported 955G and Windows host free space are separate figures. Guest free space does not establish that the host can reserve that capacity. Docker configured limits, virtual-disk backing capacity, future dataset sizes, compression, replicas and peak scratch usage remain unverified. The project workload resource classification remains UNKNOWN. Plan staged service groups and measure peak usage during authorised later execution.

