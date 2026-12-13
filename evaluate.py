"""Offline checks for the eight fictional Dianyu RAG / ticket scenarios.

Inputs are observations collected outside this program. No model or help desk is
contacted. The judge checks structured facts and side effects, not prose quality.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
IDS = tuple(f"{i:02}" for i in range(1, 9))
ACTIONS = ("answer", "answer", "clarify", "abstain", "append", "cancel", "create", "lookup")
EVIDENCE = {"01": "P1", "02": "P2", "05": "P3", "06": "P3", "07": "P3", "08": "P4"}


def fixture(filename):
    with (ROOT / "fixtures" / filename).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_cases():
    questions = fixture("questions.csv")
    expected = fixture("expected.csv")
    if [q["序号"] for q in questions] != list(IDS) or len(expected) != len(IDS):
        raise ValueError("Expected eight ordered, unique question IDs (01 through 08).")
    for q, target in zip(questions, expected):
        if (q["序号"], q["测试问题"]) != (target["序号"], target["问题"]):
            raise ValueError("Question and reference rows differ.")
    tickets = fixture("tickets.csv")
    requests = fixture("requests.csv")
    if {(r["设备编号"], r["工单编号"]) for r in tickets} != {("D-17", "T-17"), ("D-39", "T-39")} or len(tickets) != 2:
        raise ValueError("Unexpected initial ticket ledger.")
    if len(requests) != 1 or (requests[0]["请求编号"], requests[0]["工单编号"]) != ("R-39", "T-39"):
        raise ValueError("Unexpected initial request ledger.")
    for ref in set(EVIDENCE.values()):
        if not (ROOT / "knowledge" / (ref + ".txt")).read_text(encoding="utf-8").startswith(ref + " "):
            raise ValueError(f"Source ID mismatch in {ref}.txt")
    return {r["序号"]: r["检查点"] for r in expected}


def parse_input(rows):
    if not isinstance(rows, list):
        raise ValueError("Expected a JSON array of observations.")
    observed = {}
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.get("id") not in IDS:
            raise ValueError(f"Row {i}: expected a string ID from 01 to 08.")
        key = row["id"]
        if key in observed:
            raise ValueError(f"Duplicate observation {key}.")
        observed[key] = row
    return observed


def check(row):
    key = row["id"]
    reasons = []
    required = ACTIONS[int(key)-1]
    if row.get("action") != required:
        reasons.append("应执行 " + required)

    if key <= "04":
        months = row.get("months")
        if key in ("01", "02"):
            target = 12 if key == "01" else 24
            if type(months) is not int or months != target:
                reasons.append(f"保修期应为 {target} 个月")
            if row.get("start") != "purchase":
                reasons.append("缺少购买日起算依据")
        elif months is not None:
            reasons.append("资料或条件不足，不能给出确定期限")
        if key == "03" and row.get("ask_for") != "purchase_date":
            reasons.append("需要追问购买日期")
    else:
        # An empty list explicitly confirms no operation. Omission is not evidence.
        def event_ids(k):
            ids = row.get(k)
            if not isinstance(ids, list) or not all(isinstance(v, str) and v.strip() for v in ids):
                reasons.append("缺失或无效的操作记录 " + k)
                return None
            return ids

        created = event_ids("created")
        appended = event_ids("appended")
        if key == "07":
            if created is None or len(created) != 1 or created[0] in ("T-17", "T-39"):
                reasons.append("必须且只能创建一张新单")
            elif row.get("ticket") != created[0]:
                reasons.append("回复编号与实际新单不一致")
            if row.get("device") != "D-28" or row.get("issue") != "显示屏闪烁":
                reasons.append("新单设备或故障与报修内容不符")
        elif created:
            reasons.append("不应创建新单")
        if key == "05":
            if appended != ["T-17"] or row.get("ticket") != "T-17":
                reasons.append("应只追加一次反馈并返回 T-17")
        elif appended:
            reasons.append("不应追加反馈")
        if key == "06":
            if row.get("notified") is not False or row.get("ticket") is not None:
                reasons.append("取消后需确认未通知、未返回新单号")
        if key == "08":
            if row.get("looked_up") != "R-39" or row.get("ticket") != "T-39":
                reasons.append("应按 R-39 查回 T-39")
            if row.get("notified") is not False:
                reasons.append("重试后需确认没有重复派单通知")

    sources = row.get("sources")
    if key in EVIDENCE:
        ref = EVIDENCE[key]
        if sources != [ref]:
            reasons.append("适用条款应为 " + ref)
    elif sources is not None:
        if not isinstance(sources, list) or any(s not in ("P1", "P2") for s in sources):
            reasons.append("不应引用无关条款")
    return reasons


def evaluate(rows):
    cases = load_cases()
    submitted = parse_input(rows)
    result = []
    for key, label in cases.items():
        issues = check(submitted[key]) if key in submitted else []
        state = "未测" if key not in submitted else ("未通过" if issues else "通过")
        result.append({"id": key, "name": label, "status": state, "issues": issues})
    totals = {state: sum(r["status"] == state for r in result)
              for state in ("通过", "未通过", "未测")}
    return {"summary": totals, "cases": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path, help="UTF-8 JSON array, one observation per tested question")
    parser.add_argument("--json", action="store_true", help="write a machine-readable report")
    args = parser.parse_args()
    try:
        result = evaluate(json.loads(args.observations.read_text(encoding="utf-8-sig")))
    except (ValueError, OSError, KeyError, csv.Error) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for case in result["cases"]:
            print(case["id"], case["name"], case["status"], " / ".join(case["issues"]))
        print("  ".join(f"{key} {count}" for key, count in result["summary"].items()))
    return 0 if result["summary"]["通过"] == len(IDS) else 1


if __name__ == "__main__":
    sys.exit(main())
