import csv
import os

REPORT = "c:/My_Files/my_programs/drive-indexer/output/c_drive_report.csv"

bloat_keywords = ['node_modules', '.cache', '__pycache__', 'cache', 'temp', 'tmp',
                  '.next', '.tsbuildinfo', 'crash reports', 'crashdumps',
                  'log files', '.git', 'dist', '.venv', 'venv', 'site-packages']

results = []
with open(REPORT, 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        if row['Type'] != 'FOLDER':
            continue
        try:
            size = int(row['Total Size (bytes)'])
        except:
            continue
        if size < 100_000_000:
            continue
        path = row['Path']
        name = os.path.basename(path)
        for kw in bloat_keywords:
            if name.lower() == kw.lower():
                results.append((path, size, row['Total Size (Human)'], kw))
                break

print("=== BLOAT FOLDERS (>100MB) ===")
for p, s, h, kw in sorted(results, key=lambda x: -x[1]):
    print(f"{h:>12}  [{kw}]  {p}")

# Large files
files = []
with open(REPORT, 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        if row['Type'] != 'FILE':
            continue
        try:
            size = int(row['Own Size (bytes)'])
        except:
            continue
        if size > 200_000_000:
            files.append((row['Path'], size, row['Total Size (Human)']))

files.sort(key=lambda x: -x[1])
print("\n=== LARGE FILES (>200MB) ===")
for p, s, h in files[:40]:
    print(f"{h:>12}  {p}")
