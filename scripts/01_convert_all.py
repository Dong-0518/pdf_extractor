#!/usr/bin/env python3
"""步骤 1：把当前目录下的 PDF 逐页导出为 JPG，供 slice.py 人工框选。

在放有 PDF 的工作目录下运行：
    python /path/to/scripts/01_convert_all.py

输出：
    images/{篇名}/{篇名}-{页码}.jpg    页码从 1 开始

注意：导出分辨率固定为 150 dpi，必须与框选坐标一致。slice.py 是在
这些 JPG 上画框，02_process_all.py 再把像素坐标换算回 PDF 点坐标
（SCALE = 72 / 150），改了 dpi 框选坐标就全错。
"""
from pathlib import Path

import pymupdf

DPI = 150


def main():
    pdfs = sorted(Path(".").glob("*.pdf"))
    if not pdfs:
        raise SystemExit("当前目录没有找到 *.pdf，请在放有 PDF 的工作目录下运行。")

    for pdf_path in pdfs:
        # 文件名首尾空格会让 slices_{stem}.json 匹配不上，统一 strip
        stem = pdf_path.stem.strip()
        out_dir = Path("images") / stem
        out_dir.mkdir(parents=True, exist_ok=True)

        doc = pymupdf.open(pdf_path)
        n = 0
        for i, page in enumerate(doc, 1):
            pix = page.get_pixmap(dpi=DPI)
            pix.save(out_dir / f"{stem}-{i}.jpg")
            n += 1
        doc.close()
        print(f"[完成] {pdf_path.name}: {n} 页 → {out_dir}/")

    print("\n全部转完！图片在 images/ 目录下，下载到本地开始框选。")


if __name__ == "__main__":
    main()
