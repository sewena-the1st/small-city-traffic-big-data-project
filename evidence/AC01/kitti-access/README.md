# AC01 KITTI access evidence

**BLOCKED** · **PENDING_USER_ACCESS**. No authorized training images or labels were supplied. No equivalent has been requested or approved. The metadata-only run returned exit 2 with zero images, labels, pairs and manifest rows. The controlled path was absent and the profiler did not enumerate unauthorized files.

```powershell
.\.venv\Scripts\python.exe scripts/profile_images.py --controlled-root data/restricted/kitti --run-id kitti-access-20261216
.\.venv\Scripts\python.exe -m pytest -q tests/unit
```

All 35 unit tests passed, including nine synthetic-only image tests. The fixture data were confined to temporary test directories. The zero-row manifest passed contract read-back. No source hashes were produced. No restricted files were downloaded or redistributed.

[Current status](current-status.yaml) · [Access checklist](access-checklist.md) · [Official benchmark](https://www.cvlibs.net/datasets/kitti/eval_object.php) · [Registration](https://www.cvlibs.net/datasets/kitti/user_login.php) · [Terms](https://www.cvlibs.net/datasets/kitti/#copyright)

[Run report](profile-run/kitti-access-20261216/road-image-profile.json) · [Manifest](profile-run/kitti-access-20261216/road_image_manifest_v1.json) · [Exit status](profile-run/kitti-access-20261216/exit.txt) · [Instructor request](../../../docs/instructor-approval-image-equivalent.md)

AC01 awaits Phase 5 ingestion evidence.

