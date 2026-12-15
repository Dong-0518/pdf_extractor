#!/usr/bin/env python3
"""步骤 4：调用原作者 text_util.clean_text 清洗文本。

用法：
    export PDF_PARSERS_DIR=/path/to/pdf_parsers
    python /path/to/scripts/clean_with_author.py texts/China
    python /path/to/scripts/clean_with_author.py treatments/China2

输入目录里的每个 txt 清洗后写到 texts_cleaned/{输入目录名}/。

clean_text 来自 rafelafrance/pdf_parsers（MIT License）的
parse/pylib/text_util.py，做 ftfy 乱码修复、空格规范化、软连字符移除、
行末断词合并、控制字符清除。需要先装 ftfy 和 regex。
"""
import os
import sys
from pathlib import Path

pdf_parsers_dir = os.environ.get("PDF_PARSERS_DIR")
if not pdf_parsers_dir:
    raise SystemExit(
        "请先设置 PDF_PARSERS_DIR，指向克隆下来的 pdf_parsers 仓库根目录：\n"
        "  export PDF_PARSERS_DIR=/path/to/pdf_parsers"
    )
sys.path.insert(0, pdf_parsers_dir)
from parse.pylib.text_util import clean_text  # noqa: E402


def main():
    if len(sys.argv) < 2:
        print("用法: python3 clean_with_author.py <文本目录>")
        sys.exit(1)

    input_dir = Path(sys.argv[1])
    if not input_dir.is_dir():
        raise SystemExit(f"输入目录不存在: {input_dir}")

    output_dir = Path("texts_cleaned") / input_dir.name
    output_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(input_dir.glob("*.txt"))
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        cleaned = clean_text(text, eol_hyphens=True)
        out_file = output_dir / f.name
        out_file.write_text(cleaned, encoding="utf-8")
        print(f"  {f.name} → {out_file}")

    print(f"\n完成: {len(files)} 个文件 → {output_dir}/")


if __name__ == "__main__":
    main()
