# KITTI access and local validation

**BLOCKED** · **PENDING_USER_ACCESS**. The project has zero authorized images, zero labels, zero pairs and zero manifest rows. The controlled root was absent at verification. No written instructor approval exists. The access configuration records equivalent approval as `not_requested`.

Use the Object Detection Evaluation 2012 training split. KITTI requires registration and a stated purpose before downloading. Its benchmark terms specify attribution, noncommercial use and share-alike conditions for adaptations. Keep the authoritative links with the source record. [Official benchmark](https://www.cvlibs.net/datasets/kitti/eval_object.php) · [Registration policy](https://www.cvlibs.net/datasets/kitti/user_login.php) · [Copyright](https://www.cvlibs.net/datasets/kitti/#copyright)

## Access checklist

1. Visit the official benchmark and register through KITTI's official download process.
2. State the Smart City Traffic Data Platform academic project purpose.
3. Download only the permitted training images and corresponding training labels. Use only official links.
4. Place the supplied files in `data/restricted/kitti/images` and `data/restricted/kitti/labels`. Preserve each image and label filename stem. KITTI pairs the PNG and TXT files by stem.
5. Keep the controlled root local and Git-ignored. Keep image and label bytes out of Git, reports, evidence, Docker images and public dashboards.
6. In the ignored `data/restricted/kitti/README.local.md`, record authorization status, official source URL, access date, dataset/version, academic purpose, local-only restriction and observed counts. Keep credentials and private download links out of that record.
7. After confirming permission for local profiling and metadata use, record `authorization.status: authorized` and `redistribution.manifest_allowed: authorized` in the image configuration. Run the profiler with a new run ID.
8. Preserve the official terms link with the authorization record.

## Validation

```powershell
.\.venv\Scripts\python.exe scripts/profile_images.py --controlled-root data/restricted/kitti --run-id kitti-new-run
.\.venv\Scripts\python.exe -m pytest -q tests/unit/test_profile_images.py
git check-ignore data/restricted/kitti/images/000000.png data/restricted/kitti/labels/000000.txt data/restricted/kitti/README.local.md
```

Exit 0 means `VERIFIED_LOCAL` or `VERIFIED_EQUIVALENT`. Exit 1 signals invalid input, unreadable files or incomplete pairing. Exit 2 means `BLOCKED` because the source is unauthorized or the controlled directory is empty. Separate run IDs preserve earlier evidence. The profiler validates the manifest after reading it back.

Each manifest row carries image ID, controlled image and nullable label paths, byte size, decoded format and pixel dimensions, image and optional label SHA-256, origin, split, both availability flags, license reference, access status and run ID. Consumers need authorized access to load the referenced files. [Configuration](../configs/image_sources.yaml) · [Contract](../contracts/road_image_manifest_v1.yaml)

## Equivalent source

If official KITTI access cannot be obtained, use the [instructor request](instructor-approval-image-equivalent.md). An equivalent remains pending approval until written permission is recorded. Before profiling, record that decision in [decisions.md](decisions.md) and configure the equivalent's `approval_status`, `approval_evidence`, `source`, `official_url`, `license`, `license_reference`, `controlled_root`, `split`, `image_formats`, `label_extension`, `authorization_status` and `manifest_allowed`. The approved root must be under `data/restricted`, with separate `images` and `labels` folders using matching filename stems. Approval alone leaves the file validation gate pending.

