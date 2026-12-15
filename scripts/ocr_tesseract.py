#!/usr/bin/env python3
"""步骤 3：对扫描版裁出的图片做 OCR。

读取 ocr_pending/{篇名}/treatment_xxx/*.jpg，逐张识别后按文件名顺序拼接，
每个 treatment 写一个 txt 到 texts/{篇名}/。

在放有 ocr_pending/ 的工作目录下运行：
    python /path/to/scripts/ocr_tesseract.py

依赖：Tesseract 引擎本身 + pytesseract。
    conda install -c conda-forge tesseract
    pip install pytesseract pillow

没有文本层的 PDF 走这条路线；有文本层的已在步骤 2 直接提取，不需要 OCR。
"""
from pathlib import Path

import pytesseract
from PIL import Image


def main():
    input_root = Path("ocr_pending")
    output_root = Path("texts")

    if not input_root.is_dir():
        raise SystemExit("当前目录没有 ocr_pending/，请先运行 02_process_all.py。")

    for pdf_dir in sorted(input_root.iterdir()):
        if not pdf_dir.is_dir():
            continue
        out_dir = output_root / pdf_dir.name
        out_dir.mkdir(parents=True, exist_ok=True)

        for treat_dir in sorted(pdf_dir.iterdir()):
            if not treat_dir.is_dir():
                continue
            imgs = sorted(treat_dir.glob("*.jpg"))
            if not imgs:
                continue

            texts = []
            for img_path in imgs:
                img = Image.open(img_path)
                text = pytesseract.image_to_string(img, lang="eng")
                texts.append(text.strip())
                print(f"  {img_path.name}: {len(text)} 字符")

            out_file = out_dir / f"{treat_dir.name}.txt"
            out_file.write_text("\n".join(texts), encoding="utf-8")
            print(f"[完成] {pdf_dir.name}/{treat_dir.name} → {out_file}")


if __name__ == "__main__":
    main()
