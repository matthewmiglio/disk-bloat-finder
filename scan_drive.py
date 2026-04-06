"""
Drive scanner using Everything CLI (es.exe) for instant NTFS indexing.
Exports all files and folders on C: drive with sizes at all hierarchy levels.
"""

import subprocess
import time
import os
import csv
from pathlib import Path

ES_EXE = r"C:\Program Files\Everything\es.exe"
OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

EFU_FILE = OUTPUT_DIR / "c_drive_raw.efu"
REPORT_FILE = OUTPUT_DIR / "c_drive_report.csv"


def export_everything(drive_letter="C:"):
    """Use es.exe to export all files+folders on drive to EFU format (includes sizes)."""
    print(f"Exporting {drive_letter}\\ via Everything...")
    start = time.perf_counter()

    # EFU format: Filename,Size,Date Modified,Date Created,Attributes
    # folders + files
    cmd = [
        ES_EXE,
        "-path", f"{drive_letter}\\",
        "-sort", "path",
        "-export-efu", str(EFU_FILE),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error: {result.stderr}")
        return None

    elapsed = time.perf_counter() - start
    print(f"Export done in {elapsed:.2f}s")
    return EFU_FILE


def compute_folder_sizes(efu_path):
    """Parse EFU, compute cumulative folder sizes, write full report."""
    print("Parsing EFU and computing folder sizes...")
    start = time.perf_counter()

    files = []  # (path, size, is_dir, date_modified, date_created)
    folder_sizes = {}  # folder_path -> cumulative size

    with open(efu_path, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader, None)  # skip header

        for row in reader:
            if len(row) < 5:
                continue
            filepath = row[0]
            try:
                size = int(row[1]) if row[1] else 0
            except ValueError:
                size = 0
            date_mod = row[2]
            date_created = row[3]
            attrs = row[4] if len(row) > 4 else ""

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
    print(f"Writing report to {REPORT_FILE}...")
    with open(REPORT_FILE, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Path", "Type", "Own Size (bytes)", "Total Size (bytes)",
                         "Total Size (Human)", "Depth", "Date Modified", "Date Created"])

        for filepath, size, is_dir, date_mod, date_created in files:
            depth = filepath.count("\\")
            if is_dir:
                total = folder_sizes.get(filepath, 0)
                writer.writerow([filepath, "FOLDER", "", total,
                                 human_size(total), depth, date_mod, date_created])
            else:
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
    total_start = time.perf_counter()

    efu = export_everything("C:")
    if not efu:
        print("Export failed!")
        return

    count = compute_folder_sizes(efu)

    total_elapsed = time.perf_counter() - total_start
    print(f"\n=== DONE ===")
    print(f"Total time: {total_elapsed:.2f}s")
    print(f"Entries: {count:,}")
    print(f"Raw export: {EFU_FILE}")
    print(f"Full report: {REPORT_FILE}")


if __name__ == "__main__":
    main()
