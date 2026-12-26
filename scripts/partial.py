"""Plan partial-credit probes and audit a three-run CSV without network access."""
import argparse
import csv
import json
import re
from fractions import Fraction
from pathlib import Path

from bank import validate
from scorecheck import HEADER, ROUNDS

KINDS = dict(multi="複選", match="配對", order="排序", category="分類",
             drag="拖放", dropdown="下拉", label="圖片標註")


def size(q):
    k = q["type"]
    if k == "category":
        return sum(map(len, q["groups"].values()))
    return len(q[{"label": "points", "match": "pairs"}.get(k, "answer")])


def probe(q):
    k = q["type"]
    n = size(q)
    if k == "multi":
        if len(q["options"]) == n:
            return "缺少全錯選項"
        return f"正解漏選一項，不選錯項 {(n-1)}/{n}"
    if k == "label" and n == 4:
        names = [p["name"] for p in q["points"]]
        def sequence(indices):
            return "、".join(names[i] for i in indices)
        return (f"按建點順序 正例 {sequence([0,1,2,3])} 4/4，"
                f"反例 {sequence([1,2,3,0])} 0/4，混合 {sequence([0,1,3,2])} 2/4")
    if k in ("label", "match", "order"):
        if n < 3:
            return "兩格互換無法部分正確，另查有無額外選項"
        return f"全錯循環移位，混合交換末兩項 {n-2}/{n}"
    if n < 2:
        return "單一項目無法拆分"
    if k == "category":
        return f"只移錯一張卡 {n-1}/{n}"
    if not q.get("distractors") and n == 2:
        return "確認能否重用，建議增加獨立干擾項"
    if not q.get("distractors"):
        return f"交換末兩空 {n-2}/{n}"
    return f"一空選額外干擾項 {n-1}/{n}"


def records(path, questions):
    known = {q["id"]: q["type"] for q in questions}
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        if next(reader, []) != HEADER:
            raise ValueError("表頭與 scorecheck.py 不符")
        for row in reader:
            if len(row) != len(HEADER):
                raise ValueError("欄位數不符")
            run, key, kind, *data = map(str.strip, row)
            if run not in ROUNDS or known.get(key) != kind or (key, run) in rows:
                raise ValueError(f"{key} 輪次、題型、ID 或重複列異常")
            rows[key, run] = data
    return rows


def evidence(q, rows):
    key, kind = q["id"], q["type"]
    n = size(q)
    weight = None
    for run, wanted in zip(ROUNDS, ("全對", "錯誤", "部分")):
        if (key, run) not in rows:
            raise ValueError(f"缺少{run}")
        w, answer, feedback, state, ratio = rows[key, run]
        if not answer or not feedback or state != wanted:
            raise ValueError(f"{run}作答、回饋或結果不符")
        if Fraction(w) <= 0 or (weight is not None and weight != Fraction(w)):
            raise ValueError("權重為零或跨輪不一致")
        weight = Fraction(w)
        if run != "混合" and ratio:
            raise ValueError("只有混合輪部分題應填比例")
        observed = re.search(r"(\d+)\s*/\s*(\d+)", feedback)
        if observed:
            a, b = map(int, observed.groups())
            if b != n or a > n or (run == "正例" and a != n) or (run == "反例" and a):
                raise ValueError(f"{run}回饋與項數不符")
        if kind == "label" and n == 4:
            names = [p["name"].strip() for p in q["points"]]
            if not any("、" in name for name in names):
                placed = [s.strip() for s in answer.split("、")]
                if sorted(placed) != sorted(names):
                    raise ValueError(f"{run}四個標籤應各用一次，按建點順序以「、」分隔")
                hits = sum(x == y for x, y in zip(placed, names))
                expected = {"正例": 4, "反例": 0}.get(run)
                if expected is None:
                    expected = Fraction(ratio) * n
                if hits != expected:
                    raise ValueError(f"{run}實際排列答對 {hits}/4，與紀錄不符")
    part = Fraction(ratio)
    if not 0 < part < 1 or (part * n).denominator != 1:
        raise ValueError("部分比例不符合項數")
    if kind in ("label", "match", "order") and part*n == n-1:
        raise ValueError("一對一排列無法只錯一格，需另查玩法")
    if observed:
        if part != Fraction(a, b):
            raise ValueError("紀錄比例與畫面回饋不一致")
        return f"{a}/{b} 回饋吻合"
    if not re.search(r"部分正確|partially correct", feedback, re.I):
        raise ValueError("缺少分項或部分正確回饋")
    return f"部分正確，比例 {ratio} 為推算"


def run(bank, csv_path=None):
    questions = validate(json.loads(bank.read_text(encoding="utf-8-sig")), bank.parent)
    rows = records(csv_path, questions) if csv_path else None
    covered = set()
    for q in questions:
        k = q["type"]
        if k not in KINDS:
            continue
        if rows is None:
            message = probe(q)
        else:
            try:
                message = evidence(q, rows)
                covered.add(k)
            except (ValueError, ZeroDivisionError) as ex:
                message = f"待查 {ex}"
        print(q["id"], KINDS[k], message)
    if rows is not None:
        print(f"部分給分覆蓋 {len(covered)}/7")
        if len(covered) < 7:
            raise ValueError("未涵蓋 " + "、".join(v for k, v in KINDS.items() if k not in covered))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for mode in ("plan", "audit"):
        cmd = sub.add_parser(mode)
        cmd.add_argument("bank", type=Path)
        if mode == "audit":
            cmd.add_argument("csv_path", type=Path)
    args = parser.parse_args()
    try:
        run(args.bank, getattr(args, "csv_path", None))
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(1, str(exc) + "\n")
