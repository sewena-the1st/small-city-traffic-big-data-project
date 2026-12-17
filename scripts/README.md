# PowerShell platform entry point

Run `./scripts/platform.ps1 doctor`, `./scripts/platform.ps1 config` and `./scripts/platform.ps1 audit` in Windows PowerShell 5.1 after preparing the locked Python virtual environment. The doctor checks the approved host context and runs local configuration and repository checks. Config validates the declared metadata and Docker Compose model for all profiles. Audit checks required files, images and dependency pins, loopback publication and likely credentials in Git-visible text files.

Later commands return exit 2 and identify the implementing phase. Phase 2 commands perform verification only.


## Phase 3 storage workflow

Run these commands from Windows PowerShell 5.1 after the pinned Hadoop image is available locally. Stop the sequence if any command returns a nonzero exit.

```powershell
.\scripts\platform.ps1 storage-up
.\scripts\platform.ps1 storage-wait
.\scripts\platform.ps1 storage-report
.\scripts\platform.ps1 storage-layout
.\scripts\platform.ps1 storage-integrity
.\scripts\platform.ps1 storage-outage
.\scripts\platform.ps1 storage-restart
.\scripts\platform.ps1 storage-evidence
```

The storage commands append timestamped CLI evidence under [AC02](../evidence/AC02/README.md). The run ID, gate markers and generated test bytes live in ignored data/local. The NameNode initialisation decision requires a newly identified empty volume and the documented image starter. The restart sequence preserves named volumes. [Storage design](../docs/storage-design.md)

## Phase 4 source profiling

Run `.scriptsplatform.ps1 catalogue` to validate the source configuration and catalogue.
Run `.scriptsplatform.ps1 profile -RunId <new-run-id>` to profile official sources locally.
A blocked source produces a nonzero exit and a recorded status.
[Profiling and cached replay](../docs/source-profiling-method.md)
