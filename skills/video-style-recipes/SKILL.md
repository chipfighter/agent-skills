---
name: video-style-recipes
description: Remotion 工程实现、排障和交付核验。按需处理帧时序、中文文字、合成、音画同步和本机渲染问题。只讨论创意或审美时无需使用。
---

# Remotion 制作与验收

沿用项目方向和用户指定的参考。风格未定、没有参考且未授权自主选择时，先给 2–3 个方向，确定后记入项目的 `AGENTS.md` 或 `CLAUDE.md`。拍法和动效由本片目标决定。需要找视觉参考时，可以和其他作品一样选看相关旧片，只借本次有用的部分。无需翻旧项目源码或套用旧样式。

## 按问题查阅

- 渲染可能跳帧或乱序。按帧号和项目帧率计算状态，留意镜头内外的时间偏移和循环端点。查[运动与接触](references/motion-phases.md)、[镜头交接](references/transitions.md)或[抠像与合成](references/footage-fx.md)。
- 核对[中文排版与字幕](references/chinese-type.md)、[音画同步](references/timeline-cues-and-review.md)或[音轨剪接](references/music-editing.md)。节拍、声音偏移、矩形和视口换算可取用[计算函数](assets/remotion/rhythm-kit.tsx)。
- 环境报错按症状查[本机记录](references/local-env.md)。具体 API 按项目版本查 `remotion-best-practices` 的相应章节。可运行 `node <技能目录>/scripts/remotion-lint.mjs <工程目录>` 排查常见代码风险，结合上下文核实命中项。

按交付目标验证。工程检查能否打开、跳帧及所需的编辑功能。成片核对最终导出、原速播放、关键帧与接缝。仅测过静帧或信号时说明未验证的部分。
