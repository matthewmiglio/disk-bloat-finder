"""
Scan an NTFS drive using Everything CLI (es.exe) and generate a size report.

Usage:
    python scan_drive.py
    python scan_drive.py D:
    python scan_drive.py E: -o my_report.csv
    python scan_drive.py C: -t 10

Arguments:
    drive               Drive letter to scan (default: C:)
    -o, --output        Output report CSV path (default: output/<DRIVE>_drive_report.csv)
    -t, --threshold     Minimum file/folder size in MB to include (default: 0, all)

Requires Everything (voidtools.com) to be running with es.exe at the default path.
Exports all files/folders via EFU, computes cumulative folder sizes, and writes
a CSV report with path, type, sizes, depth, and timestamps.
"""

import subprocess
import sys
import time
import os
import csv
from pathlib import Path

ES_EXE = r"C:\Program Files\Everything\es.exe"
OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


def export_everything(drive_letter, efu_file):
    """Use es.exe to export all files+folders on drive to EFU format (includes sizes)."""
    print(f"Exporting {drive_letter}\\ via Everything...")
    start = time.perf_counter()

    cmd = [
        ES_EXE,
        "-path", f"{drive_letter}\\",
        "-sort", "path",
        "-export-efu", str(efu_file),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error: {result.stderr}")
        return None

    elapsed = time.perf_counter() - start
    print(f"Export done in {elapsed:.2f}s")
    return efu_file


def compute_folder_sizes(efu_path, report_file, min_size=0):
    """Parse EFU, compute cumulative folder sizes, write full report."""
    print("Parsing EFU and computing folder sizes...")
    start = time.perf_counter()

    files = []  # (path, size, is_dir, date_modified, date_created)
    folder_sizes = {}  # folder_path -> cumulative size

    with open(efu_path, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader, None)  # skip header

        for row in reader:
            if len(row) < 3:
                continue
            filepath = row[0]
            try:
                size = int(row[1]) if row[1] else 0
            except ValueError:
                size = 0

            # EFU format: Filename, Size, Date Modified, Attributes
            # (Date Created is not included in the EFU export)
            date_mod = row[2] if len(row) > 2 else ""
            attrs = row[3] if len(row) > 3 else ""
            date_created = ""

            # Attribute 16 (0x10) = FILE_ATTRIBUTE_DIRECTORY
            try:
                is_dir = (int(attrs) & 16) != 0 if attrs else False
            except ValueError:
                is_dir = False
            files.append((filepath, size, is_dir, date_mod, date_created))

            # accumulate size into all parent folders
            parent = os.path.dirname(filepath)
            while parent and parent != filepath:
                folder_sizes[parent] = folder_sizes.get(parent, 0) + size
                filepath_prev = parent
                parent = os.path.dirname(parent)
                if parent == filepath_prev:
                    break

    # Write report
    print(f"Writing report to {report_file}...")
    with open(report_file, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Path", "Type", "Own Size (bytes)", "Total Size (bytes)",
                         "Total Size (Human)", "Depth", "Date Modified", "Date Created"])

        for filepath, size, is_dir, date_mod, date_created in files:
            depth = filepath.count("\\")
            if is_dir:
                total = folder_sizes.get(filepath, 0)
                if min_size and total < min_size:
                    continue
                writer.writerow([filepath, "FOLDER", "", total,
                                 human_size(total), depth, date_mod, date_created])
            else:
                if min_size and size < min_size:
                    continue
                writer.writerow([filepath, "FILE", size, size,
                                 human_size(size), depth, date_mod, date_created])

    elapsed = time.perf_counter() - start
    print(f"Report done in {elapsed:.2f}s")
    print(f"Total entries: {len(files):,}")
    return len(files)


def human_size(nbytes):
    """Convert bytes to human-readable string."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(nbytes) < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} PB"


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Scan a drive using Everything CLI and generate a size report.")
    parser.add_argument("drive", nargs="?", default="C:", help="Drive letter to scan (default: C:)")
    parser.add_argument("-o", "--output", default=None,
                        help="Output report CSV path (default: output/<DRIVE>_drive_report.csv)")
    parser.add_argument("-t", "--threshold", type=int, default=0,
                        help="Minimum file size in MB to include in the report (default: 0, include all)")
    args = parser.parse_args()

    drive = args.drive
    if not drive.endswith(":"):
        drive += ":"
    drive = drive.upper()

    efu_file = OUTPUT_DIR / f"{drive[0]}_drive_raw.efu"
    report_file = Path(args.output) if args.output else OUTPUT_DIR / f"{drive[0]}_drive_report.csv"

    total_start = time.perf_counter()

    efu = export_everything(drive, efu_file)
    if not efu:
        print("Export failed!")
        return

    count = compute_folder_sizes(efu, report_file, args.threshold * 1_000_000)

    total_elapsed = time.perf_counter() - total_start
    print(f"\n=== DONE ===")
    print(f"Total time: {total_elapsed:.2f}s")
    print(f"Entries: {count:,}")
    print(f"Raw export: {efu_file}")
    print(f"Full report: {report_file}")


if __name__ == "__main__":
    main()
