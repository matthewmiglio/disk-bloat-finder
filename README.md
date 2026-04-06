# Drive Indexer

A Windows drive analysis tool that indexes an entire NTFS drive and identifies storage bloat. Uses [Everything](https://www.voidtools.com/) for instant NTFS indexing, then analyzes the results to find large cache directories and wasteful files.

## Setup

### Prerequisites

1. **Python 3.6+**
2. **Everything** — Install from [voidtools.com](https://www.voidtools.com/)
   - The Everything service must be running in the background
   - The CLI tool (`es.exe`) must be available at `C:\Program Files\Everything\es.exe`

No Python packages are required — only the standard library is used.

## Usage

### 1. Scan the drive

```bash
python scan_drive.py
```

This exports all files and folders on the C: drive via the Everything CLI, computes cumulative folder sizes, and writes a full report to `output/c_drive_report.csv`.

The report includes path, type (file/folder), own size, total size (with human-readable format), depth, and timestamps.

### 2. Find bloat

```bash
python find_bloat.py
```

Analyzes the report CSV and surfaces common bloat sources — `node_modules`, `.cache`, `__pycache__`, `.next`, `.git`, `venv`, and others. Reports folders over 100 MB and files over 200 MB, sorted largest-first.
