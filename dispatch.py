"""Check one isolated first-dispatch target per row. Python 3.10+, no network."""
import argparse
import csv
import json
from pathlib import Path
import sys

HEADER = ["case", "ticket_ids", "delivery_ids", "complete"]
LABELS = {
    "ticket": "同一次报修出现多张工单",
    "delivery": "同一目标收到多次首次派单",
    "missing_ticket": "缺少工单",
    "missing_delivery": "缺少首次派单",
    "unknown": "记录尚未齐全",
    "ok": "符合一单一次派单的约定",
}


def ids(raw):
    if raw == "":
        return []
    values = [s.strip() for s in raw.split("|")]
    if any(not s for s in values):
        raise ValueError("编号之间用 | 分隔，不留空项")
    return values


def check(row):
    """Rows must be scoped to a single request, recipient, channel and event."""
    if set(row) != set(HEADER) or any(not isinstance(v, str) for v in row.values()):
        raise ValueError("列数或表头有误")
    if not row["case"].strip() or row["complete"] not in ("yes", "no"):
        raise ValueError("case 必填，complete 必须为 yes 或 no")
    tickets = ids(row["ticket_ids"])
    deliveries = ids(row["delivery_ids"])
    counts = [len(set(tickets)), len(set(deliveries))]
    issues = [code for n, code in zip(counts, ("ticket", "delivery")) if n > 1]
    if row["complete"] == "yes":
        issues += [code for n, code in zip(counts, ("missing_ticket", "missing_delivery")) if not n]
    elif not issues:
        issues.append("unknown")
    result = "review" if issues == ["unknown"] else "fail" if issues else "pass"
    return dict(case=row["case"].strip(), tickets=counts[0], deliveries=counts[1],
                result=result, reasons=issues or ["ok"], complete=row["complete"])


def run(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if reader.fieldnames != HEADER:
            raise ValueError("需要表头 " + ",".join(HEADER))
        results = [check(row) for row in reader]
    if not results or len({r["case"] for r in results}) != len(results):
        raise ValueError("需要至少一个样本，且 case 不可重复")
    return results


def main():
    parser = argparse.ArgumentParser(description="离线核对首次派单，仅读取本地 CSV")
    parser.add_argument("csv", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        rows = run(args.csv)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"输入有误，{exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for row in rows:
            reasons = "、".join(LABELS[k] for k in row["reasons"])
            print(row["case"], row["result"], reasons, sep="\t")
    return int(any(r["result"] != "pass" for r in rows))


if __name__ == "__main__":
    sys.exit(main())
