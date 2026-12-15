# 测量命令与字段

按问题选一节即可。逐镜头取帧和镜头表见 [逐镜头拆解](shot-breakdown.md)。

## 准备

- 需要 `ffmpeg`、`ffprobe`。运行 `.mjs` 脚本用 Node 18 以上。以下命令从项目目录执行，把 `scripts/` 替换为本技能的脚本目录，路径含空格时加引号。
- 用项目里的工作副本。路径报错时改用短文件名，如 `work/a.mp4`，另记原文件名和来源。部分脚本在视频旁写固定名称的文件，重跑前留好要对照的版本。拼图脚本会尝试复制系统字体到工作目录的 `_font.ttf`，找不到字体时可能没有时间码。
- 对比片分段测。2026-11-23 本机实测，同一条拼接视频整片估为 71.75 BPM，单段为 129.25 BPM。切片后记录原片起点，引用原片时间时加回偏移量。

```bash
ffmpeg -ss 1 -i work/a.mp4 -t 14.9 -c:v libx264 -crf 16 -c:a aac work/a_part1.mp4
```

## 总览、硬切与主色

```bash
node scripts/analyze.mjs work/a.mp4 work/b.mp4
```

每条视频输出 `<名字>_analysis.json`、场景分数 `<名字>_scene.txt` 和各覆盖一半时长的 `<名字>_sheet1.png`、`<名字>_sheet2.png`。`--interval 1` 改为每秒抽一帧，`--no-sheet` 不出拼图，`--no-crop` 关闭黑边检测。

| 字段 | 怎么读 |
|---|---|
| `contentCrop` | 检测到的内容区，格式为宽、高、左边距、上边距。硬切与主色按内容区计算，拼图仍保留原画面。 |
| `cuts`、`cutTimes`、`avgShotSec`、`cutsPer10s` | 硬切数、切点秒数、平均镜头时长、每 10 秒硬切数。单帧突变可能误报，渐变或遮挡转场可能漏报。 |
| `movingFrac` | 场景变化分数超过 0.02 的帧占比。低于 0.05 时常见于接近静止的片段，细小动作仍需看帧。 |
| `palette` | 面积前十的颜色及占比、平均亮度与饱和度。面积小的强调色可能排不进前十。 |
| `bpm`、`beatPhaseSec` | 估计速度和拍点相位。速度可能减半或翻倍，精确对齐前用下文的音乐工具核对。 |
| `cutsOnHalfBeat`、`cutsOnHalfBeatChance` | 落在半拍网格 ±50 ms 内的切点数 / 总切点数，以及随机基线。实际比例明显高于基线才支持踩点判断。 |
| `cutsNearOnset`、`cutsNearOnsetChance` | 落在任意起音 ±50 ms 内的切点数 / 总切点数，以及随机基线。起音也可能来自人声或音效。 |
| `loudnessDbPer2s` | 每 2 秒的信号能量（dB），用来找停顿或突增。整体响度 LUFS 见成片质检。 |

没有音轨时省略音频字段。没有硬切时，`0/0` 无法说明是否踩点。

## 局部逐帧条与素材拼图

```bash
node scripts/strips.mjs work/a.mp4 12.0 14.0 3 a_transition.png
node scripts/strips.mjs work/b.mp4 4.6 6.2 4 b_strip.png --crop 968:1294:56:314 --cols 8
node scripts/footage-sheet.mjs work/sheets/ work/clip1.mp4 work/clip2.mp4 work/clip3.mp4
```

- `strips.mjs` 依次接收视频、起止秒数、步长帧数和输出文件。相对输出路径以视频所在目录为准。有黑边时手动传 `--crop`，可沿用上文 `contentCrop` 的有效值。用 `--cols` 和 `--width` 调整列数和单格宽度。
- 只有 4–12 帧的短转场可先每 2–3 帧看一次，交接处用步长 1。慢动画可先每 10–15 帧取样。片尾制作说明看不清时裁局部放大。需要精确时刻时核对原片帧时间戳，尤其是可变帧率素材。
- `footage-sheet.mjs` 每条素材均匀取 5 帧拼成一行，`--per` 可改取帧数。指定目录里每 8 行一张拼图。

## 画面密度

```bash
node scripts/density.mjs work/a.mp4 --from 1 --to 16 --fps 30
```

输出 `<名字>_density.json`。脚本将整帧缩至 480×270，默认按 30 fps 采样，黑边会计入面积。比较版本时统一画幅、分析窗口和采样率，另记 `--fps`，JSON 里的 `fps` 是源视频帧率。

| 字段 | 怎么读 |
|---|---|
| `accentMean`、`accentMax` | 高饱和且有一定亮度的像素占比的均值、峰值。看帧核对这些颜色是否承载重点。 |
| `coverMedian`、`coverMean` | 与该帧最常见底色明显不同的像素占比的中位数、均值。 |
| `contrastMean` | 各帧亮度标准差的均值。 |
| `changeMean`、`framesOver10`、`framesOver40` | 相邻采样帧亮度变化超过 25 的像素平均占比，以及该比例超过 10%、40% 的帧占比。大幅变化也可能来自硬切。 |
| `firstHitSec`、`firstFloodSec` | 变化面积首次达到 40%、高饱和色面积首次达到 50% 的时刻。未达到时为 `null`。 |
| `perSec` | 每秒的高饱和色面积、非底色面积和变化比例。 |

## 音乐与节拍网格

```bash
node scripts/music.mjs work/song.mp3
node scripts/kickcheck.mjs work/song_cut.wav 128 --offset 0
```

- `music.mjs` 估算 BPM 和拍点相位，按四拍一小节打印全频与低频能量。低频比上一小节跳升至少 6 dB 的位置可能是 drop 或副歌。想从第 0 秒起拍时，可从核实过的小节起点截取。
- `kickcheck.mjs` 接收文件和 BPM，`--offset` 指定第 0 拍秒数，默认从第 4 秒分析 24 秒，短片可改 `--from` 和 `--dur`。脚本把各频段能量折叠到一拍。若已听出底鼓，`sub` 或 `low` 峰值在 +0–40 ms 常表示网格接近底鼓。持续偏后时可按偏移量后移网格并复听。`mid`、`click` 可辅助查拍手、踩镲。频段本身无法确认声源。

## 形状匹配

```bash
node scripts/spot.mjs work/eye.mp4 --mode dark --thr 28 --region 300,150,1000,600 --every 0.5
node scripts/spot.mjs work/fire.mp4 --mode bright --thr 90 --from 4 --to 7 --every 0.5
```

`dark` 取低于灰度阈值的像素，`bright` 取高于阈值的像素。`--every` 单位为秒，`--region x0,y0,x1,y1` 用原视频像素坐标。输出所有符合阈值的像素的中心和等效半径。多个亮点或暗块会拉偏中心，可缩小范围。匹配两镜时可按中心平移、按半径比缩放后看交接帧。

## 动作光流

需要定位动作快慢、停顿、晃动或循环时再跑。需要 Python 3、NumPy 和前述视频工具。本机用 `py -3.12`，保留 `-X utf8` 避免中文乱码，环境说明见 video-style-recipes 的 `references/local-env.md`。本机实测 34 秒、60 fps 的视频约需 2 分 20 秒，4.5 秒片段需十几秒。

```powershell
py -3.12 -X utf8 scripts/motion-qa/motion.py work/ref.mp4 --out work/ref_motion
py -3.12 -X utf8 scripts/motion-qa/motion.py work/mine.mp4 --out work/mine_motion
```

对照两版 `motion.json` 的 `summary`，结合逐帧序列 `series` 和动作段 `segments` 定位差异。只比较相同条件下两边都有有效样本的项，缺值不补零。

| 字段 | 怎么读 |
|---|---|
| `动作用时_中位秒`、`动作最快速度_中位px每秒`、`动作速度_快的那10%` | 看完整动作耗时、速度峰值和快速运动。速度按画宽 1920 折算，结合帧确认主体。 |
| `快起慢停_占比%`、`慢起慢停_占比%` | 对比动作起停方式。 |
| `没有明显动作_占比%`、`最长没动作秒` | 看停顿总量与最长空档。 |
| `原地晃动_面积%`、`镜头在动_占比%` | 前者看扣除镜头运动后每秒 30–150 像素的小幅运动面积，后者看镜头运动时间。 |
| `画面重播_占比%` | 核对是否有意循环。短镜头缺少足够的重播窗口时，0% 不能证明没有重复。 |

## 成片质检

```powershell
py -3.12 -X utf8 scripts/motion-qa/qa.py work/a.mp4 --out work/a_qa --style promo
```

- 用 `--expect-size 1920x1080`、`--expect-dur 15` 传入项目要求的尺寸和秒数。只查规格、构图和声音等项目时加 `--skip-motion` 跳过光流。
- `--style` 可选 `calm` 讲述、`promo` 快剪、`mv` 音乐短片。分段参数 `--sections "0-12:promo,12-:mv"` 优先。未指定时用原作者通用样片范围。档位和构图阈值仅供排查，不为消除警告改变已定的风格或节奏。
- 纯色大底可用 `--allow-solid-bg` 跳过画面空旷判断，固定界面可用 `--fixed-layout` 跳过构图变化判断。`compose` 保留已测原值。黑场开头和片尾定格可能触发黑帧、冻帧提示，回到对应时间核对。
- 无音乐无人声的纯拟音或环境声用 `--no-music --no-voice --sfx`。保留响度实测和真峰值检查，超过 -1 dBTP 会提醒，无需强行拉到 -14 LUFS。单传 `--sfx` 仍可能检查踩点。质检按拍点 ±80 ms 判断，少于 4 个硬切时不判断倾向，和上文的半拍统计分开看。

先读 `qa_report.json` 的 `items`，再核对 `counts` 和 `verdict`。报告生成后，有“不通过”项返回 2，否则返回 0。通过只覆盖实测单项。报告问题时区分不通过、警告、缺测（样本不足或分析失败）、跳过（关闭或不适用）和待人工复核，说明原因。

`images` 列出联系表、手机尺寸图，动态检查还会输出开头与运动最密集处的 2.4 秒逐帧条（每格 0.2 秒）和 `motion.json`。待复核项要实际看帧或复听，写清核对的片段和发现。仅生成预览图时仍保留待复核状态。

`scripts/motion-qa/` 来自 chuspeeism/code-video-director（MIT，2026-11-24 取用，许可证在同目录）。本地为 `qa.py` 增加纯拟音检查，区分缺测、待复核和跳过，并将风格阈值改为参考。
