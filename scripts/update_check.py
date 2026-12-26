"""Offline comparison for an in-place Wayground label question revision."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from bank import validate


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def load(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    questions = validate(data, path.parent)
    records = {}
    for q in questions:
        digest = None
        if q.get("file"):
            image = (path.parent / q["file"]).resolve()
            require(image.is_relative_to(path.parent.resolve()), "圖檔超出題庫目錄")
            digest = hashlib.sha256(image.read_bytes()).hexdigest()
        records[q["id"]] = (q, digest)
    return {k:v for k,v in data.items() if k != "questions"}, records


def compare(before, after, target, labels=None, replace_image=False):
    meta, old = load(before)
    new_meta, new = load(after)
    require(meta == new_meta, "測驗層級資料有差異")
    require(list(old) == list(new), "題數、題號或題序不符")
    require(target in old, "找不到指定題號")
    changed = [k for k in old if old[k] != new[k]]
    require(changed == [target], f"預期僅修改 {target}，實際變動 {changed}")
    a, ha = old[target]
    b, hb = new[target]
    require(a["type"] == b["type"] == "label", "原題與新題必須都是圖片標註題")
    for key in ("seconds", "points_expected", "weight", "score", "partial_credit"):
        require(a.get(key) == b.get(key), f"{key} 設定異動")
    if replace_image:
        require(ha and hb and ha != hb, "圖片內容未變更")
    pts = b["points"]
    if labels is not None:
        require(len(pts) == labels, "標籤數與指定數量不同")
    require(len({p["name"].strip() for p in pts}) == len(pts), "有重複標籤")
    return (f"{len(old)} 題，僅 {target} 異動，標籤 {len(a['points'])} → {len(pts)}，"
            f"圖檔內容{'已變更' if ha != hb else '未變更'}。需在教師端另查實際設定與落點。")


def resource(url, editing):
    u = urlsplit(url)
    require(u.scheme == "https" and u.netloc.lower() in ("wayground.com","www.wayground.com"),
            "非支援的 Wayground 教師網址")
    suffix = "/edit" if editing else ""
    match = re.fullmatch(r"/activity/admin/quiz/([A-Za-z0-9_-]+)" + suffix + "/?", u.path)
    require(match, "請核對教師頁與編輯頁路徑")
    return match.group(1)


def verify_urls(original, editor, published, before, after):
    require(resource(original, False) == resource(editor, True) == resource(published, False),
            "資源 ID 不一致")
    require(before == after == "受限制的", "原始及發布後狀態須均為受限制的")
    return "所提供的三個網址同屬原測驗，前後可見度紀錄均為受限制的。"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    parser.add_argument("target")
    parser.add_argument("--labels", type=int)
    parser.add_argument("--replace-image", action="store_true")
    keys = ("original", "editor", "published", "before", "after")
    for key in keys:
        parser.add_argument("--" + key)
    args = parser.parse_args()
    try:
        print(compare(args.old, args.new, args.target, args.labels, args.replace_image))
        values = [getattr(args, key) for key in keys]
        if any(v is not None for v in values):
            require(all(values), "網址及可見度紀錄不完整")
            print(verify_urls(*values))
        else:
            print("未提供網址和可見度，只完成題庫比對。")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, str(exc) + "\n")


if __name__ == "__main__":
    main()
