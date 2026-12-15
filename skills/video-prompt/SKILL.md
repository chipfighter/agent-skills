---
name: video-prompt
description: 写作或修改视频生成提示词，处理参考素材、连续镜头和生成偏差。只讨论拍法、做分镜、剪辑或写代码动效时不需要。
---

# 视频提示词

只写或改提示词时直接交付所需文本，不启动生成或补做分镜。局部修改保留原意、动作、台词和镜头边界。拍法、表演和措辞按当前意图判断。旧稿只在修改同一镜、核对特定接点或用户指定时查相关部分。

沿用已定风格和参考。新项目没定风格、没有参考，也没授权自主选择时，先给 2–3 个方向。定下后写入项目的 `AGENTS.md` 或 `CLAUDE.md`。

## 遇到具体问题再查

- 遇到具体风险时，按版本、模式和症状查[实测偏差](references/model-pitfalls.md)或[可灵 4.0](references/pitfalls-kling.md)。旧样片的现象不外推到新模型。不要为规避旧问题改动剧情、人物行动或拍摄意图。
- 多份[参考素材](references/reference-images.md)标明编号和用途。需要精确匹配某一刻时查[关键帧](references/keyframes.md)。特定模式或素材限制影响交付时才核实工具能力。
- 分段生成按前段实际结尾[接戏](references/shots-and-joins.md)，核对动作、位置、持物和声音。按需查[路线标注](references/route-annotation.md)、[手绘停帧实测](references/stylized.md)或[角色声音](references/voices.md)。

## 实际制作

按用户指定的平台和授权范围执行。遇到超时先查原任务，避免重复提交。看片、局部重拍或留档时查[返修与留档](references/revisions.md)。新观察先留项目，用户同意后再更新技能。
