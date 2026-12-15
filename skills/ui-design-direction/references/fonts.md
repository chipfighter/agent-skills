# 字体与中文排版

## 字体选择与授权

- 优先沿用品牌字体。下表仅供参考，常见字体和表外字体都可选。用真实文案比较可读性、字重、字符覆盖、加载成本与品牌契合度。`subset_font.py` 会列出缺字。
- 可从字体厂商、官方仓库、授权平台或项目已有资产取用。核实具体版本的来源与许可是否覆盖实际用途，包括网页嵌入、子集化、再分发或制作标志。
- 表内许可核实于 2026-11-24，依据为 Google Fonts 官方仓库的 METADATA 和各字体 GitHub 仓库中的许可证文件。

## 中文（简体）

| 字体 | 授权 | 从哪下载 | 用途 |
|---|---|---|---|
| 思源黑体 / Noto Sans SC | OFL | GitHub adobe-fonts/source-han-sans；Google Fonts | 字重齐全（Google Fonts 版是可变字体），正文和界面 |
| 思源宋体 / Noto Serif SC | OFL | GitHub adobe-fonts/source-han-serif；Google Fonts | 正文、长文、编辑感的标题 |
| 霞鹜文楷 LXGW WenKai | OFL | GitHub lxgw/LxgwWenKai | 楷体风格，文艺、阅读类 |
| 得意黑 Smiley Sans | OFL | GitHub atelier-anchor/smiley-sans | 窄长、带倾斜的黑体，标题 |
| 站酷小薇 LOGO 体 ZCOOL XiaoWei | OFL | Google Fonts | 标题，用前看样张 |
| 站酷庆科黄油体 ZCOOL QingKe HuangYou | OFL | Google Fonts | 圆润粗壮，标题 |
| 站酷快乐体 ZCOOL KuaiLe | OFL | Google Fonts | 活泼，标题 |
| 马善政毛笔楷书 Ma Shan Zheng | OFL | Google Fonts | 毛笔楷书，标题 |
| 志莽行书 Zhi Mang Xing | OFL | Google Fonts | 行书，标题 |
| 龙藏体 Long Cang | OFL | Google Fonts | 手写，标题 |
| 刘建毛草 Liu Jian Mao Cao | OFL | Google Fonts | 草书，标题 |

繁体和香港字形：LXGW WenKai TC、Chiron Hei HK、Chiron Sung HK，都是 OFL，在 Google Fonts 上。

**不在表里的原因**
- 霞鹜新晰黑、霞鹜新致宋：用的是 IPA 字体许可协议，条款和 OFL 不同，用前读原文。
- MiSans、HarmonyOS Sans、阿里巴巴普惠体、OPPO Sans：厂商说可以免费商用，但用的是各自的协议，条款不一样，没有逐条核实。用前到官方页面读协议原文。
- 微软雅黑、宋体、苹方等系统字体：本机能显示不代表可以再分发或做商标。用作网页字体、转曲、嵌入或标志前核对具体字体和用途的许可。未确认时只列入本机回退字体栈。

## 英文（全部来自 Google Fonts，全部 OFL）

| 角色 | 字体 |
|---|---|
| 无衬线（界面、正文） | Instrument Sans（宽度轴）、Schibsted Grotesk、Hanken Grotesk、Familjen Grotesk、Bricolage Grotesque（光学尺寸和宽度轴，细节古怪）、Host Grotesk、Funnel Sans、Geologica（锐度和草书轴）、Onest、Golos Text、Albert Sans、Public Sans、IBM Plex Sans、Radio Canada Big、Rethink Sans、Chivo、Epilogue、Darker Grotesque、Mona Sans / Hubot Sans（宽度轴）、Atkinson Hyperlegible Next（重视易读性） |
| 宽度可变、窄体（标题） | Archivo（宽度轴）、Anybody（宽度变化很大）、Big Shoulders |
| 衬线（正文、长文） | Newsreader（光学尺寸）、Literata、Source Serif 4、Spectral、Libre Caslon Text、EB Garamond、Crimson Pro、Petrona、Besley、Brygada 1918、Gelasio、Alegreya、IBM Plex Serif |
| 展示衬线（大标题） | Young Serif、Gloock、Bodoni Moda |
| 等宽 | JetBrains Mono、IBM Plex Mono、Martian Mono（宽度轴）、Fragment Mono、DM Mono |
| 展示 | Funnel Display、Unbounded、Syne、Anton、Climate Crisis、Dela Gothic One、Shrikhand |

## 中英混排

- 英文和数字需要单独配字时，可把拉丁字体放在前面，如 `font-family: "Source Serif 4", "Noto Serif SC", serif;`。按实际字形检查大小、字重和基线，必要时用 `@font-face` 的 `size-adjust` 调整。
- 若中文里的引号、破折号、省略号过窄，可在拉丁字体的 `unicode-range` 中排除 U+2018–201D、U+2014、U+2026，让中文字体接管。英文段落标明 `lang="en"`，单独检查标点。
- 中英文间距沿用项目规范。试用 `text-autospace` 时，检查目标浏览器的支持情况和回退效果。

## 中文排版

- 按字体、屏幕和内容密度调整字号、字距、行高与行长。用真实段落试读，检查换行时能否顺利找到下一行。
- 首行缩进、段间距和对齐方式按版式选，检查段落分界。两端对齐（`text-align: justify`）时留意混排或窄栏里的过大空隙。
- 需要收紧标点时，可试 `text-spacing-trim` 或字体支持的 `font-feature-settings: "palt"`。对比开关前后的字距，尤其留意中文冒号后接英文时是否挤得过紧。
- **断行**：优先让浏览器自然换行，检查标题断词、段末孤字和窄屏溢出。确需绑定的短词或数值与单位可用 `<span style="white-space: nowrap">`，再用窄屏和放大字号复查。
- 强调：先确认字体提供斜体字形。浏览器合成倾斜影响易读性时，改用字重、颜色或着重号（`text-emphasis`）。
- 核实加载的字重和可变字体范围，避免回退到邻近字重或合成粗体。
- 竖排（`writing-mode: vertical-rl`）时检查标点位置和数字朝向。引号按语言和项目规范选用。

## 网页字体加载

- 中文字体文件较大时，按内容和加载情况选择：
  - 内容固定的页面：`py -3.12 scripts/subset_font.py 字体文件 --scan 页面目录 --out 字体目录`，只保留用到的字。脚本里拼出来、页面加载后才出现的文字（“已复制”“另外 4 个”之类），用 `--text` 补上；改完文案要重新子集化。字体声明了保留字体名时，用 `--family` 换名，`@font-face` 里也用新名字。
  - 内容会变的站点：按 unicode-range 分片（Google Fonts 处理中文就是这样），或者只给标题用网页字体，正文用系统字体。
- 在目标网络下检查字体加载。外部服务不稳定时，可在许可范围内自托管或使用 CDN。嵌入式预览可能限制外部样式表，保留系统字体回退。
- 系统字体回退栈：
  - 黑体类：`"PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif`
  - 宋体类：`"Songti SC", "STSong", "SimSun", "Noto Serif CJK SC", serif`
