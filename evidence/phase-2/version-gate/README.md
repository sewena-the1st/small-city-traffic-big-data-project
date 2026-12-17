# Spark interpreter version gate

**Current status** PASSED. [Reported verification](result.md).

## Earlier registry diagnostics

**Earlier status** BLOCKED. The exact image remains pinned and the Windows diagnostics reached both endpoints. Docker Desktop failed both attempts to pull it, despite downloading some layers on retry. Local image architecture, bundled Python version and the packaged Spark/PySpark comparison remain unverified.

- [Windows Registry diagnostics](windows-registry-diagnostics.txt) — DNS and TCP 443 succeeded, HTTPS returned the authentication challenge (401), and Docker continued to report the `desktop-linux` context and Linux OS type.
- [Windows content-host diagnostics](windows-content-diagnostics.txt) — A and AAAA resolved, TCP 443 succeeded and the content host root returned HTTP 403.
- [Exact image, pull exits and pending inspection](pull-and-image-status.txt) — content-host DNS failure first, Registry-host DNS failure on retry, exit 1 each.
- [Locked input hashes and prior validation](locked-inputs.txt).

The lock is Linux AMD64 with published Spark/PySpark 3.5.8. The upstream recipe uses distribution `python3` from Jammy, which indicates the Python 3.10 family. Both driver and workers already select the same image and `python3` in Compose. Verify the actual bundled patch, Python executable, Spark release and PySpark package in the exact local image after a successful pull. The Windows Python 3.12 lock remains separate.

**Earlier action** Have the network administrator verify Docker Desktop backend DNS and HTTPS routing for `registry-1.docker.io`, `auth.docker.io` and `production.cloudfront.docker.com`. If this network requires an approved proxy, check Docker Desktop **Settings → Resources → Proxies → Containers proxy** against that policy, then retry the same digest. The diagnostics establish a Windows-versus-daemon discrepancy and do not identify the specific policy that caused it. [Docker Desktop allowlist](https://docs.docker.com/desktop/enterprise/allow-list/) · [Docker Desktop proxy settings](https://docs.docker.com/desktop/settings-and-maintenance/settings/#proxies)


