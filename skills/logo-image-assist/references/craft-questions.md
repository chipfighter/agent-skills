# 切分、试色与重建

以下命令在技能目录下运行。输入输出改用项目实际路径。先用 `--help` 查参数。

## 候选图

```sh
py -3.12 scripts/split_grid.py <原图> --out <切图目录>
py -3.12 scripts/review_sheet.py <候选图...> --out <对照图> --save-marks <单图目录>
py -3.12 scripts/overview.py <候选目录...> --out <总览图>
```

核对 `index.png`。边界不对时按实际布局设置 `--rows`、`--cols`、`--crop` 或 `--equal`。对照已有稿时可给 `review_sheet.py` 加 `--ref`，需要保留说明时加 `--keep-caption`。

## 形状与字形

```sh
py -3.12 scripts/trace.py <位图> --out <描摹.svg>
py -3.12 scripts/color_variants.py <描摹.svg> --list
py -3.12 scripts/color_variants.py <描摹.svg> --out <目录> --assign "<形状号=色号,...>" --palette "<名称:色值,...>"
py -3.12 scripts/text_to_path.py --font <字体文件> --text "<原文>" --out <字形.svg>
py -3.12 scripts/overlay.py <原图.png> <重建图.png> --out <叠图.png>
```

- 粘连时可试 `trace.py --mode color --colors <颜色数>` 或手工整理。检查闭合和镂空。使用 `fill-rule="evenodd"` 时，从该点到外部穿越边界奇数次填色，偶数次留空。
- 字体转路径前核实授权。对照原文逐字核对笔画和间距，保留有意的形状差异与视觉补偿。
- 比较相同尺寸的单色轮廓，红色是原稿多出的区域，蓝色是重建稿多出的区域。彩色和半透明效果另看实际渲染。
- 已安装 `logo-design` 时可选用其 `render_png.py`、`svg_audit.py` 等工具。查相似图形可用 `search_library.py --industry <行业> --summary`，结果不能替代商标检索。
