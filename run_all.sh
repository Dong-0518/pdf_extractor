#!/usr/bin/env bash
# 一键跑完步骤 1–4。在放有 PDF 和 slices_*.json 的工作目录下运行：
#   bash /path/to/run_all.sh
#
# 前提：已设置 PDF_PARSERS_DIR，且已装好 pymupdf、pillow、pytesseract、
# tesseract 引擎、ftfy、regex。
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 步骤 1：PDF → 150 dpi JPG（已有 images/ 时可跳过，注释掉下面这行）
python "$HERE/scripts/01_convert_all.py"

# 步骤 2：按 slices 分流，有文本层直接提取，扫描版裁图
python "$HERE/scripts/02_process_all.py"

# 步骤 3：扫描版裁图做 OCR
python "$HERE/scripts/ocr_tesseract.py"

# 步骤 4：统一用原作者 clean_text 清洗两条路线的文本
for dir in treatments/*/ texts/*/; do
  [ -d "$dir" ] || continue
  python "$HERE/scripts/clean_with_author.py" "$dir"
done

echo
echo "完成。texts_cleaned/{篇名}/ 下每个 treatment 一个 txt，可直接喂 FloraTraiter："
echo "  parse-treatments --treatment-dir <平铺目录> --json-dir <输出> --html-file <可视化>"
