# elaeagnaceae-pdf-ocr

把分类学文献 PDF 转成可供 [FloraTraiter](https://github.com/rafelafrance/FloraTraiter) 解析的纯文本。
本仓库只放脚本，不含任何文献 PDF、页面图像或提取结果。

流程参照 FloraTraiter 的 PDF 预处理方案（Folk 等，2024，*Applications in Plant Sciences*），
原论文流程为：

```
PDF → images → slice.py 人工框选 → OCR → stitch.py → clean_text → extract_traits.py
```

## 本仓库实现的流程

```
PDF
 └─ 01_convert_all.py     PyMuPDF 逐页导出 150 dpi JPG
     └─ images/{篇名}/{篇名}-{页码}.jpg
         └─ slice.py      人工框选描述正文（原作者 GUI，需本地运行）
             └─ slices_{篇名}.json
                 └─ 02_process_all.py   按有无文本层分流
                     ├─ 有文本层 → PyMuPDF 按框裁剪区域直接提取
                     │              └─ treatments/{篇名}/treatment_XXX.txt
                     └─ 扫描版   → 按框裁剪成图像
                                    └─ ocr_pending/{篇名}/treatment_XXX/*.jpg
                                        └─ ocr_tesseract.py   Tesseract 逐框识别
                                            └─ texts/{篇名}/treatment_XXX.txt
                                                └─ clean_with_author.py  原作者 clean_text 清洗
                                                    └─ texts_cleaned/{篇名}/treatment_XXX.txt
                                                        └─ parse-treatments（FloraTraiter）
```

## 与原论文流程的两处偏离

**1. OCR 引擎换成 Tesseract。** 原论文只写 “OCR is conducted on the text in each bounding box”，
没有规定引擎。作者仓库里的 `ocr_images.py` 用 LM Studio 调 Chandra-OCR 视觉模型，
但那需要 GPU。本流程改用 Tesseract（英文语言包），可在无 GPU 的服务器上批量跑。

**2. 没有 stitch.py。** 作者的 `pdf_parsers` 仓库已归档，`stitch.py` 被移除。
其功能由“按 treatment 分目录”替代：同一 treatment 的框裁图放进独立子目录，
OCR 出来天然就是拼好的文本，不需要再拼接。

另外，有文本层的 PDF 根本不做 OCR——直接 `page.get_text()` 得到的文字比 OCR 更准确，
所以 `02_process_all.py` 先检测文本层再分流。

## 依赖

```bash
pip install -r requirements.txt
```

Tesseract 引擎本身要单独装：

```bash
conda install -c conda-forge tesseract    # 或 sudo apt install tesseract-ocr
```

`clean_with_author.py` 依赖原作者的 `pdf_parsers` 仓库，不随本仓库分发：

```bash
git clone https://github.com/rafelafrance/pdf_parsers.git
export PDF_PARSERS_DIR=/path/to/pdf_parsers
```

`slice.py`（人工框选用的图形界面）同样来自该仓库，需要 poppler-utils。

## 用法

所有脚本都相对**当前工作目录**读写，请把 PDF 和 `slices_*.json` 放在同一个工作目录下，
在该目录下运行：

```bash
cd /path/to/workdir
bash /path/to/elaeagnaceae-pdf-ocr/run_all.sh
```

或分步执行：

```bash
python /path/to/scripts/01_convert_all.py     # PDF → images/
# 此时把 images/ 下载到本地，用 slice.py 框选，slices_*.json 放回工作目录
python /path/to/scripts/02_process_all.py     # 分流：treatments/ 与 ocr_pending/
python /path/to/scripts/ocr_tesseract.py      # 扫描版 OCR → texts/
export PDF_PARSERS_DIR=/path/to/pdf_parsers
python /path/to/scripts/clean_with_author.py texts/China
python /path/to/scripts/clean_with_author.py treatments/China2
```

`texts_cleaned/{篇名}/` 下每个 treatment 一个 txt。FloraTraiter 的 `--treatment-dir`
只认平铺目录，需要先把各篇的 txt 合并到一个目录再喂：

```bash
mkdir -p all_treatments
find texts_cleaned -name "*.txt" -exec cp {} all_treatments/ \;
parse-treatments --treatment-dir all_treatments --json-dir output_json --html-file output.html
```

## 框选约定

`slices_{篇名}.json` 由 `slice.py` 生成，坐标是 150 dpi 页面图像上的像素坐标。
框必须按阅读顺序排列；`start` 标记为真的框表示一个新 treatment 的开头；
图版、插图等非文本区域不框选。`02_process_all.py` 用 `SCALE = 72 / 150`
把像素坐标换算回 PDF 点坐标，所以导出分辨率必须保持 150 dpi。

## 已知限制

- 文本层检测只看前 3 页。前 3 页是封面或目录且为图片时会被误判为扫描版。
- OCR 之后没有人工校对环节。小字号拉丁名、双栏排版、老扫描件容易出现 `rn/m/n` 混淆，
  下游解析前建议抽查。
- `01_convert_all.py` 会重新导出 `images/`，覆盖已有页面图；重新框选前请先备份 `slices_*.json`。

## 许可

MIT，见 [LICENSE](LICENSE)。`clean_with_author.py` 依赖的 `parse/pylib/text_util.py`
来自 rafelafrance/pdf_parsers，同为 MIT License，本仓库未复制其源码。
