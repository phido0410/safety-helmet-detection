"""Dựng lại reports/audit/review.html: phần SHEL5K lấy từ audit_items.json (không chạy lại YOLO, nên khớp kết quả kiểm định
đã ghi) + bốn tập ngoài miền OOD-1..4 (chỉ xem): nhãn AI gán kèm ghi chú, vùng bỏ qua, khung YOLO26l đề xuất và quyết định cho
từng khung, ảnh nào nằm trong phiếu sinh viên đã kiểm tra (data/<đợt>/review/check_NN_<ảnh>.jpg) và sinh viên sửa gì
(reports/ood_label_checks.csv), nguồn ảnh. Ảnh đọc trực tiếp từ data/<đợt>/images (không commit), trang chỉ chứa tên tệp.

    .venv/bin/python scripts/build_review_page.py
"""
import json
import re
from html import escape
from pathlib import Path

import pandas as pd
from PIL import Image

OUT = Path("reports/audit")
SETS = {  # tập → (các đợt thu thập, vai trò)
    "OOD-1": (["ood"], "Tuần 9: tìm lỗi của M2; khách quan cho M0–M2."),
    "OOD-2": (["ood2", "ood2b"], "Gán xong trước khi có kết quả M3; dùng để kiểm tra M3."),
    "OOD-3": (["ood3", "ood3b"], "Phép thử cuối của mô hình ở tuần 9."),
    "OOD-4": (["ood4"], "Đánh giá độc lập bản triển khai cuối (kế hoạch chốt trước ở reports/ood4/plan.md)."),
}
CLS = {"pwh": 3, "pnh": 4}  # cùng mã lớp với SHEL5K để trang dùng chung màu
GUIDE = Path("docs/huong_dan_gan_nhan_ngoai_mien.md")


def text(v):
    return "" if pd.isna(v) else str(v)


def md(s):
    """Một dòng markdown của hướng dẫn → HTML an toàn (chỉ giữ chữ đậm và mã)."""
    s = escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", s)


def guideline():
    """Các nhóm quy tắc đánh số trong docs/huong_dan_gan_nhan_ngoai_mien.md + đoạn mở đầu."""
    intro, groups, cur = [], [], None
    for line in GUIDE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            title = line[3:].strip()
            cur = None if title == "Lịch sử quy tắc" else {"title": title, "items": []}
            if cur:
                groups.append(cur)
        elif cur is None and not groups and line and not line.startswith("#"):
            intro.append(line.strip())
        elif cur is not None and line.strip():
            if re.match(r"\d+\. ", line):
                cur["items"].append(line.strip())
            elif cur["items"]:
                cur["items"][-1] += " " + line.strip()
            else:
                cur["items"].append(line.strip())
    return {"intro": md(" ".join(intro)), "groups": [{"title": g["title"], "items": [md(i) for i in g["items"]]} for g in groups]}


def checks():
    """(đợt, ảnh) → số phiếu, phần (ngẫu nhiên / không chắc), sinh viên sửa gì; số ảnh trên phiếu lấy từ tệp phiếu thật."""
    df = pd.read_csv("reports/ood_label_checks.csv")
    sets = df.drop_duplicates("set").set_index("set")
    fixes = {(r.set, r.image): (r.kind, r.note) for r in df.dropna(subset=["image"]).itertuples()}
    out = {}
    for batch, row in sets.iterrows():
        files = sorted(Path(f"data/{batch}/review").glob("check_*.jpg"))
        assert len(files) == row.checked, f"{batch}: {len(files)} phiếu, CSV ghi {row.checked}"
        for f in files:
            no, name = int(f.name[6:8]), f.name[9:]
            out[(batch, name)] = {"no": no, "part": "random" if no > row.checked - row.random else "unsure",
                                  "fix": fixes.get((batch, name))}
    for (batch, name), (kind, _) in fixes.items():
        assert (batch, name) in out, f"ảnh sinh viên sửa không có trên phiếu: {batch} {name}"
    return out, sets


def batch_items(set_id, batch, step, chk):
    """Mọi ảnh còn được gán nhãn của một đợt (ảnh bị bỏ đã chuyển sang data/<đợt>/skipped)."""
    rep = Path("reports") / batch
    rv = pd.read_csv(rep / "labels_review.csv", dtype={"box": "Int64"})
    boxes, ign = pd.read_csv(rep / "boxes.csv"), pd.read_csv(rep / "ignore.csv")
    props = json.loads((rep / "proposals.json").read_text())
    src = pd.read_csv(rep / "sources.csv").set_index("file")
    items = []
    for p in sorted(Path(f"data/{batch}/images").glob("*.jpg")):
        W, H = Image.open(p).size
        n = lambda x1, y1, x2, y2: [round(x1 / W, 5), round(y1 / H, 5), round(x2 / W, 5), round(y2 / H, 5)]
        r_img = rv[rv["image"] == p.name]
        lab_rows, lab = r_img[r_img["cls"].isin(["pwh", "pnh"])], boxes[boxes["image"] == p.name]
        ign_rows, ig = r_img[r_img["cls"] == "ignore"], ign[ign["image"] == p.name]
        # boxes.csv / ignore.csv được label_ood.py build ghi theo đúng thứ tự dòng của labels_review.csv
        assert len(lab_rows) == len(lab) and len(ign_rows) == len(ig), f"{batch} {p.name}: số hộp không khớp"
        assert (lab_rows["cls"].values == lab["cls"].values).all(), f"{batch} {p.name}: lớp không khớp"
        labels = [[CLS[b.cls], *n(b.x1, b.y1, b.x2, b.y2), text(r.note), text(b.headwear),
                   "AI tự thêm (YOLO không đề xuất)" if pd.isna(r.box)
                   else ("khung YOLO, AI sửa lại khung" if pd.notna(r.x1) else "khung YOLO")]
                  for r, b in zip(lab_rows.itertuples(), lab.itertuples())]
        ignore = [[*n(b.x1, b.y1, b.x2, b.y2), text(r.note)] for r, b in zip(ign_rows.itertuples(), ig.itertuples())]
        dec = {int(r.box): (r.cls, text(r.note)) for r in r_img.itertuples() if pd.notna(r.box)}
        proposals = [[*n(*b[:4]), round(b[4], 2), *dec.get(i, ("", ""))] for i, b in enumerate(props.get(p.name, []))]
        s = src.loc[p.name]
        items.append({"set": set_id, "batch": batch, "step": step, "dir": f"../../data/{batch}/images", "file": p.name,
                      "labels": labels, "ignore": ignore, "proposals": proposals, "check": chk.get((batch, p.name)),
                      "source": {"site": text(s.source), "title": text(s.title), "url": text(s.url),
                                 "license": text(s.license), "author": text(s.author)}})
    return items


def main():
    audit = json.loads((OUT / "audit_items.json").read_text(encoding="utf-8"))
    chk, check_sets = checks()
    ood_items, sets = [], []
    for set_id, (batches, role) in SETS.items():
        items = [it for k, b in enumerate(batches, 1) for it in batch_items(set_id, b, k, chk)]
        ood_items += items
        srcs = pd.Series([it["source"]["site"] for it in items])
        news = int(srcs.str.contains(r"\.").sum())  # tên miền báo, khác "Mixkit" / "Wikimedia Commons"
        sets.append({
            "id": set_id, "role": role, "batches": batches, "images": len(items),
            "pwh": sum(l[0] == 3 for it in items for l in it["labels"]),
            "pnh": sum(l[0] == 4 for it in items for l in it["labels"]),
            "ignore": sum(len(it["ignore"]) for it in items),
            "sources": {"Ảnh báo Việt Nam": news, "Khung hình video Mixkit": int((srcs == "Mixkit").sum()),
                        "Wikimedia Commons (địa danh Việt Nam)": int((srcs == "Wikimedia Commons").sum())},
            "checked": int(check_sets.loc[batches, "checked"].sum()), "random": int(check_sets.loc[batches, "random"].sum()),
            "fixes": [{"batch": it["batch"], "no": it["check"]["no"], "file": it["file"], "kind": it["check"]["fix"][0],
                       "note": it["check"]["fix"][1]} for it in items if it["check"] and it["check"]["fix"]],
        })
    sets[-1]["extra"] = Path("reports/ood4/ignore_check.txt").read_text(encoding="utf-8").splitlines()[1:]
    summary = Path("reports/ood_label_checks_output.txt").read_text(encoding="utf-8").splitlines()[:3]
    data = {**audit, "ood": {"sets": sets, "items": ood_items, "summary": summary, "guide": guideline()}}
    template = (Path(__file__).parent / "audit_review_template.html").read_text(encoding="utf-8")
    (OUT / "review.html").write_text(template.replace("/*__AUDIT_DATA__*/null", json.dumps(data, ensure_ascii=False)),
                                     encoding="utf-8")
    for s in sets:
        print(f"{s['id']}: {s['images']} ảnh, {s['pwh']} pwh + {s['pnh']} pnh, {s['ignore']} vùng bỏ qua; "
              f"phiếu kiểm tra {s['checked']} ảnh, sinh viên sửa {len(s['fixes'])}; nguồn {s['sources']}")
    print(f"SHEL5K: {len(audit['items'])} ảnh (từ audit_items.json) → {OUT / 'review.html'}")


if __name__ == "__main__":
    main()
