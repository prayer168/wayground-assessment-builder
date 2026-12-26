"""Generate a three-run worksheet and compare observed totals offline."""
import csv
import json
import sys
from fractions import Fraction
from pathlib import Path

ROUNDS = ("正例", "反例", "混合")
STATES = ("全對", "部分", "錯誤", "未評")
HEADER = ["輪次", "ID", "題型", "權重", "實際作答", "可見回饋", "結果", "部分比例"]


def init(bank, output):
    qs = json.loads(Path(bank).read_text("utf-8-sig"))["questions"]
    if not qs or len({q["id"] for q in qs}) != len(qs):
        raise ValueError("題庫空白或 ID 重複")
    with open(output, "x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        for run in ROUNDS:
            for q in qs:
                writer.writerow([run, q["id"], q["type"], 1, "", "", "", ""])


def check(path, run, *summary):
    if run not in ROUNDS or len(summary) != 5:
        raise ValueError("請提供輪次、四項題數與答對率")
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        if next(reader, []) != HEADER:
            raise ValueError("表頭不符")
        rows = list(reader)
    ids = {r[1] for r in rows if len(r) == 8}
    seen = set()
    counts = [0] * 4
    score = total = Fraction(0)
    for row in rows:
        if len(row) != 8 or row[0] not in ROUNDS:
            raise ValueError("列格式或輪次錯誤")
        if row[0] != run:
            continue
        _, q, kind, weight, answer, feedback, state, ratio = map(str.strip, row)
        if not all([q, kind, answer, feedback]) or q in seen or state not in STATES:
            raise ValueError(f"{q} 未完成、重複或結果無效")
        seen.add(q)
        counts[STATES.index(state)] += 1
        if state != "部分" and ratio:
            raise ValueError(f"{q} 非部分題不填比例")
        if state == "未評":
            continue
        w = Fraction(weight)
        part = Fraction(ratio) if state == "部分" else Fraction(state == "全對")
        if w <= 0 or (state == "部分" and not 0 < part < 1):
            raise ValueError(f"{q} 權重或比例錯誤")
        score += w * part
        total += w
    if not seen or seen != ids:
        raise ValueError("缺題或無資料")
    ok = counts == list(map(int, summary[:4]))
    print(run, "全對、部分、錯誤、未評", counts, "平台", *summary[:4])
    if total:
        pct = 100 * score / total
        rounded = int(pct + Fraction(1, 2))
        print(f"推算 {float(score):g}/{float(total):g} = {float(pct):g}% → {rounded}%")
        if summary[4] != "-":
            ok &= rounded == int(summary[4])
    elif summary[4] != "-":
        raise ValueError("沒有計分題，無法比對百分比")
    print("平台百分比", summary[4] if summary[4] != "-" else "未顯示，僅核對題數")
    if not ok:
        raise ValueError("結算有差異，請回查逐題紀錄和平台設定")
    print("已提供的結算欄位吻合")


if __name__ == "__main__":
    try:
        if len(sys.argv) == 4 and sys.argv[1] == "init":
            init(*sys.argv[2:])
        elif len(sys.argv) == 9 and sys.argv[1] == "check":
            check(*sys.argv[2:])
        else:
            raise ValueError("init bank.json runs.csv 或 check runs.csv 輪次 全對數 部分數 錯誤數 未評數 百分比")
    except (ValueError, KeyError, OSError, ZeroDivisionError) as exc:
        sys.exit(str(exc))
