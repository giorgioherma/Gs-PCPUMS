# Marketplace development runtime

Owner-approved Python 3.14 migration on dev/marketplaces_solution only. Owner verified Python 3.14.11, pip check, upstream import and 24/24 Prague structured listings. The four direct dependencies are recorded in requirements-marketplaces.txt; this is not a full environment lock. Python 3.14 has native zstd; do not copy the Python 3.12 backports.zstd pin. Vendored upstream metadata remains unchanged (Python >=3.13, older Playwright pin); use source imports rather than installing that package.

Windows clean environment:

```powershell
py -3.14 -m venv .venv314
.\.venv314\Scripts\python.exe -m pip install -r requirements-marketplaces.txt
.\.venv314\Scripts\python.exe -m pip check
.\.venv314\Scripts\python.exe -m playwright install chromium
.\.venv314\Scripts\python.exe -m unittest -v
```

Root branch has no active GitHub Actions workflow at the inspected baseline. Nested upstream workflows are not active. Next: verify clean dependency installation and full engine regression on 3.14; retain Python 3.12 until passed. No production runtime, schedule or source activation changes.
