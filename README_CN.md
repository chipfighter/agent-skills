# Agent Skills

[English](README.md)　·　[安装](#安装)　·　[图像与视频生成](#图像与视频生成)　·　[视频分析与制作](#视频分析与制作)　·　[设计](#设计)　·　[工程](#工程)

**18 个适用于 Claude Code、Codex 和 Antigravity 的中文技能。** 可以从一段参考片里拆出镜头和节拍，找出一组图标中漏掉的细节，也可以追查反复出现的 Bug。

## 安装

按任务选一个技能就可以开始。下面用 [Skills CLI](https://github.com/vercel-labs/skills) 单独安装图标和标志处理工具。

```sh
npx skills add chipfighter/agent-skills --skill logo-image-assist
```

[手动安装和工具依赖](#手动安装和工具依赖) · [全部技能文件夹](skills/)

## 15 个图标只切出 14 个，少了哪一个？

> 把这张图里的图标分别导出成透明 PNG，标出需要我检查的地方。

![输入图标表、透明图标节选、检查报告。第 7 格漏掉了齿轮，第 10 格偏小，第 11 格碰到边界。](assets/icon-check-zh.png)

第 7 格的齿轮颜色和灰底太接近，去底时一起消失了。[切图脚本](skills/logo-image-assist/scripts/icon_sheet.py) 在报告中标出了这个问题。这次有 7 格需要复核。

<details>
<summary>使用仓库中的测试图复现</summary>

先准备好 Python、Pillow 和 NumPy。在刚下载的仓库根目录运行以下命令。

```sh
python tests/icon-sheet/make_sheets.py input
python skills/logo-image-assist/scripts/icon_sheet.py input/sheet-line-4x4.png --out line --count 15 --palette "#2B2B2B,#9CC3F5" --names "check,search,home,star,heart,cloud,gear,bookmark,shield,square,bell,calendar,leaf,sparkle,mail"
```

[测试图生成器](tests/icon-sheet/make_sheets.py) 刻意加入了几处容易出错的细节。对照 `line/qa.png` 和 `line/report.json` 查看每个提示，再判断原图和切图是否需要修改。

</details>

## 图像与视频生成

| 想解决的问题 | 技能 |
| --- | --- |
| 拆分镜，预演构图与关键画面 | [storyboard-preview](skills/storyboard-preview/SKILL.md) |
| 多张参考图各取所需，改图时保留指定细节 | [image-prompt](skills/image-prompt/SKILL.md) |
| 写视频生成提示词，处理关键帧与前后镜头衔接 | [video-prompt](skills/video-prompt/SKILL.md) |
| 用三维白模验证机位、走位和遮挡 | [white-model-animation](skills/white-model-animation/SKILL.md) |
| 对照原要求核实图片细节，检查局部修改是否影响其他区域 | [image-spec-check](skills/image-spec-check/SKILL.md) |
| 跨场景、跨会话跟踪素材、衔接和返修 | [long-video-workflow](skills/long-video-workflow/SKILL.md) |
| 把拟音、环境声和音效对齐画面 | [post-production-sound](skills/post-production-sound/SKILL.md) |

## 视频分析与制作

| 想解决的问题 | 技能 |
| --- | --- |
| 拆解参考片，测量剪辑点、节拍和运动轨迹 | [video-reference-breakdown](skills/video-reference-breakdown/SKILL.md) |
| 检查 Remotion 帧时序、中文排版、转场和音画同步 | [video-style-recipes](skills/video-style-recipes/SKILL.md) |

拆片时可以让助手找到离第一个重拍最近的切点，展示切点前后两帧，算出画面和重拍相差多少毫秒。

**网页里淡入正常，为什么导出后错拍了？** 从仓库根目录运行 `node skills/video-style-recipes/scripts/remotion-lint.mjs <项目目录>`。用 `transition: opacity 300ms ease` 做测试时，[检查脚本](skills/video-style-recipes/scripts/remotion-lint.mjs) 报出了 `css-transition`。这段过渡依赖浏览器时钟。可以改为按当前帧计算透明度，再核对渲染结果。

## 设计

| 想解决的问题 | 技能 |
| --- | --- |
| 设计网页和应用界面，核对不同宽度和实际交互状态 | [ui-design-direction](skills/ui-design-direction/SKILL.md) |
| 切分图标、字体转曲、描摹标志、对照重建前后的 SVG | [logo-image-assist](skills/logo-image-assist/SKILL.md) |

## 工程

| 想解决的问题 | 技能 |
| --- | --- |
| 澄清会影响交付的需求分歧 | [spec-grill](skills/spec-grill/SKILL.md) |
| 写出能捕获原始故障的回归测试 | [test-first](skills/test-first/SKILL.md) |
| 找到偶发故障的复现条件与根因 | [bug-diagnosis](skills/bug-diagnosis/SKILL.md) |
| 评审模块边界和改动成本 | [arch-review](skills/arch-review/SKILL.md) |
| 实施跨模块变更，接手未完成的项目 | [engineering-autonomy](skills/engineering-autonomy/SKILL.md) |
| 复盘用户反馈，判断哪些经验可以推广 | [session-retro](skills/session-retro/SKILL.md) |
| 精简 Agent 指引，验证技能何时会触发 | [agent-doc-writing](skills/agent-doc-writing/SKILL.md) |

## 手动安装和工具依赖

把选中技能的**整个文件夹**复制到对应目录，保留脚本和参考资料。安装后新开会话。

| 客户端 | 个人技能目录 |
| --- | --- |
| Claude Code | `~/.claude/skills/` |
| Codex | `~/.agents/skills/` |
| Antigravity | `~/.gemini/config/skills/` |

示例中的 Claude Code 入口路径应为 `~/.claude/skills/logo-image-assist/SKILL.md`。部分技能会引用同级目录的其他技能，使用对应功能时再补装。

- 视频分析使用 FFmpeg、ffprobe 和 Node.js。Python 测量脚本需要 NumPy。网页截图工具使用 Node.js 22+。
- 图片核对和界面检查按需使用 Pillow、NumPy、Chrome 或 Edge。字体和 SVG 工具依赖见相应技能。Windows 上可用 `py -3.12` 替代 `python`。
- 实际生成图片或视频时使用你选择的模型或服务。只写提示词可以直接使用。

## 许可

原创部分采用 [MIT](LICENSE)。第三方内容请查阅[运动分析许可](skills/video-reference-breakdown/scripts/motion-qa/LICENSE)、[Remotion 脚本来源](skills/video-style-recipes/scripts/THIRD_PARTY.md) 和 [agent-doc-writing](skills/agent-doc-writing/THIRD_PARTY.md)、[arch-review](skills/arch-review/THIRD_PARTY.md)、[bug-diagnosis](skills/bug-diagnosis/THIRD_PARTY.md)、[spec-grill](skills/spec-grill/THIRD_PARTY.md)、[test-first](skills/test-first/THIRD_PARTY.md) 的来源说明。

[中文排版](skills/video-style-recipes/references/chinese-type.md)和[转场](skills/video-style-recipes/references/transitions.md)中的部分方法整理自《俯仰观照》的 fy-code-animation，原作者允许免费分享，禁止转卖相关材料。
