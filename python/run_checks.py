import csv
import sqlite3
import sys

conn = sqlite3.connect("records.db")

with open("data\\sample_records.csv", "r", newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    rows = [
        (
            int(row["record_id"]),
            row["group_name"],
            row["status"],
            row["score"],
        )
        for row in reader
    ]

conn.execute("DROP TABLE IF EXISTS records")
conn.execute(
    """
    CREATE TABLE records (
        record_id INTEGER PRIMARY KEY,
        group_name TEXT,
        status TEXT,
        score TEXT
    )
    """
)
conn.executemany(
    "INSERT INTO records (record_id, group_name, status, score) VALUES (?, ?, ?, ?)",
    rows,
)
conn.commit()

total = conn.execute("SELECT COUNT(*) FROM records").fetchone()[0]
by_status = conn.execute("SELECT status, COUNT(*) FROM records GROUP BY status").fetchall()
not_ok = conn.execute("SELECT * FROM records WHERE status != 'ok'").fetchall()
out_of_range = conn.execute("SELECT * FROM records WHERE status = 'ok' AND (CAST(score AS INTEGER) < 0 OR CAST(score AS INTEGER) > 100)").fetchall()
avg_by_group = conn.execute("SELECT group_name, ROUND(AVG(CAST(score AS REAL)), 2) FROM records WHERE status = 'ok' GROUP BY group_name").fetchall()
all_rows = conn.execute("SELECT * FROM records").fetchall()
conn.close()

not_ok_ids = {row[0] for row in not_ok}
out_of_range_ids = {row[0] for row in out_of_range}

anomalies = []
for row in all_rows:
    record_id = row[0]
    reasons = []
    if record_id in not_ok_ids:
        reasons.append("status_not_ok")
    if record_id in out_of_range_ids:
        reasons.append("score_out_of_range")
    if reasons:
        anomalies.append(list(row) + [";".join(reasons)])

with open("anomalies.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(["record_id", "group_name", "status", "score", "reason"])
    writer.writerows(anomalies)

lines = [
    f"Total rows: {total}",
    f"By status: {by_status}",
    f"Not ok: {not_ok}",
    f"Out of range: {out_of_range}",
    f"Avg by group: {avg_by_group}",
    f"Anomalies exported: {len(anomalies)}",
]

with open("summary_report.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

print("\n".join(lines))
print("Reloaded records from data\\sample_records.csv and saved summary_report.txt and anomalies.csv")

if anomalies:
    sys.exit(1)
sys.exit(0)
