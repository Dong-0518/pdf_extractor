#!/usr/bin/env python3
"""
步骤 2：批量处理 slices_*.json
- 有文本层的PDF → 按框选坐标直接从PDF提取文字（输出到 treatments/{篇名}/）
- 扫描版PDF(无文本层) → 按框选坐标裁剪图片（输出到 ocr_pending/{篇名}/treatment_xxx/，待OCR）

在放有 PDF 和 slices_*.json 的工作目录下运行：
    python /path/to/scripts/02_process_all.py

依赖步骤 1 导出的 images/{篇名}/，扫描版裁图时要用。
"""
import json
import re
from pathlib import Path

import pymupdf
from PIL import Image

DPI = 150
SCALE = 72.0 / DPI  # 像素坐标 -> PDF点坐标


def get_page_num(image_path: str) -> int:
    """从图片文件名提取页码（0-based），兼容 xxx-1.jpg / xxx-01.jpg"""
    m = re.search(r"-(\d+)\.[^.]+$", Path(image_path).name)
    return int(m.group(1)) - 1 if m else 0


def has_text_layer(pdf_path: Path) -> bool:
    """检测PDF是否有文本层（检查前3页）

    局限：只查前 3 页。若前 3 页是封面或目录且为图片，而正文有文本层，
    会被误判为扫描版。遇到这种情况请人工指定。
    """
    doc = pymupdf.open(pdf_path)
    for page in doc[: min(3, doc.page_count)]:
        if page.get_text("text").strip():
            doc.close()
            return True
    doc.close()
    return False


def extract_text_from_pdf(pdf_path: Path, slices_json: Path, out_dir: Path):
    """有文本层：按框选坐标从PDF提取文字"""
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(pdf_path)

    with open(slices_json, encoding="utf-8") as f:
        pages = json.load(f)

    treatment_num = 0
    blocks = []

    for page_data in pages:
        page_idx = get_page_num(page_data["path"])
        if page_idx >= doc.page_count:
            continue
        page = doc[page_idx]

        for box in page_data["boxes"]:
            if box["start"] and blocks:
                treatment_num += 1
                (out_dir / f"treatment_{treatment_num:03d}.txt").write_text(
                    "\n".join(blocks), encoding="utf-8"
                )
                blocks = []

            x0, y0 = box["x0"] * SCALE, box["y0"] * SCALE
            x1, y1 = box["x1"] * SCALE, box["y1"] * SCALE
            if x0 > x1:
                x0, x1 = x1, x0
            if y0 > y1:
                y0, y1 = y1, y0

            text = page.get_text("text", clip=pymupdf.Rect(x0, y0, x1, y1), sort=True)
            if text.strip():
                blocks.append(text.strip())

    if blocks:
        treatment_num += 1
        (out_dir / f"treatment_{treatment_num:03d}.txt").write_text(
            "\n".join(blocks), encoding="utf-8"
        )

    doc.close()
    return treatment_num


def crop_slices_to_images(pdf_path: Path, slices_json: Path, out_dir: Path, images_root: Path):
    """扫描版：按框选坐标裁剪图片，按treatment分目录，待后续OCR"""
    stem = pdf_path.stem.strip()
    img_dir = images_root / stem
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(slices_json, encoding="utf-8") as f:
        pages = json.load(f)

    treatment_num = 0
    current_dir = None
    box_idx = 0

    for page_data in pages:
        img_name = Path(page_data["path"]).name
        img_file = img_dir / img_name
        if not img_file.exists():
            candidates = list(img_dir.glob(f"*{Path(img_name).stem.split('-')[-1]}*"))
            if candidates:
                img_file = candidates[0]
            else:
                continue

        image = Image.open(img_file)

        for box in page_data["boxes"]:
            if box["start"]:
                treatment_num += 1
                current_dir = out_dir / f"treatment_{treatment_num:03d}"
                current_dir.mkdir(parents=True, exist_ok=True)
                box_idx = 0

            if current_dir is None:
                continue

            box_idx += 1
            x0, y0 = box["x0"], box["y0"]
            x1, y1 = box["x1"], box["y1"]
            if x0 > x1:
                x0, x1 = x1, x0
            if y0 > y1:
                y0, y1 = y1, y0

            cropped = image.crop((x0, y0, x1, y1))
            cropped.save(current_dir / f"{img_file.stem}_{box_idx:02d}.jpg")

    return treatment_num


def main():
    images_root = Path("images")

    pdfs = sorted(Path(".").glob("*.pdf"))
    if not pdfs:
        raise SystemExit("当前目录没有找到 *.pdf，请在放有 PDF 的工作目录下运行。")

    for pdf_path in pdfs:
        stem = pdf_path.stem.strip()
        slices_json = Path(f"slices_{stem}.json")

        if not slices_json.exists():
            print(f"[跳过] 无slices文件: {slices_json.name}（还没框选？）")
            continue

        if has_text_layer(pdf_path):
            n = extract_text_from_pdf(pdf_path, slices_json, Path("treatments") / stem)
            print(f"[文本提取] {pdf_path.name}: {n} 个 treatment → treatments/{stem}/")
        else:
            n = crop_slices_to_images(
                pdf_path, slices_json, Path("ocr_pending") / stem, images_root
            )
            print(f"[扫描裁图] {pdf_path.name}: {n} 个 treatment → ocr_pending/{stem}/（待OCR）")

    print("\n处理完成！")
    print("  有文本层的 → treatments/ 目录下，每个treatment一个txt")
    print("  扫描版的   → ocr_pending/ 目录下，每个treatment一个子目录装着裁剪好的小图，需要OCR")


if __name__ == "__main__":
    main()
