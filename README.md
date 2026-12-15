<div align="center">

<img src="assets/banner.svg" width="100%" alt="aigc-skills: 把 AI 生图生视频，变成可以导演的事 · Direct AI image and video like a film crew.">

[![Skills](https://img.shields.io/badge/skills-7-16161D)](#skills) [![License: MIT](https://img.shields.io/badge/license-MIT-16161D)](LICENSE) [![Claude Code](https://img.shields.io/badge/Claude_Code-skills-E4533A)](#install) [![Codex](https://img.shields.io/badge/Codex-skills-E4533A)](#install)

</div>

按任务选用这七个技能，处理图片和视频提示词、分镜预演、画面核对、长片衔接与后期音效。

<sub>Seven skills for image and video prompts, storyboards, visual checks, continuity and sound editing.</sub>

<a id="skills"></a>

## 技能 · Skills

<table>
<tr><td colspan="2"><b>规划</b> · <sub>Plan</sub></td></tr>
<tr>
<td width="96" align="center"><img src="assets/frames/long-video-workflow.svg" width="84" alt=""></td>
<td><a href="skills/long-video-workflow/SKILL.md"><b>long-video-workflow</b></a> · 长片<br>
跟踪多场景或分批制作中的素材状态、镜头衔接与局部返工。<br>
<sub>Tracks assets, shot continuity and revisions across scenes and production batches.</sub></td>
</tr>
<tr><td colspan="2"><b>设计</b> · <sub>Design</sub></td></tr>
<tr>
<td width="96" align="center"><img src="assets/frames/storyboard-preview.svg" width="84" alt=""></td>
<td><a href="skills/storyboard-preview/SKILL.md"><b>storyboard-preview</b></a> · 分镜<br>
把创意做成分镜表，按需要用构图小样、预览图或白模核对镜头。<br>
<sub>Turns an idea into a shot table and checks framing with optional sketches, previews or 3D blocking.</sub></td>
</tr>
<tr>
<td width="96" align="center"><img src="assets/frames/white-model-animation.svg" width="84" alt=""></td>
<td><a href="skills/white-model-animation/SKILL.md"><b>white-model-animation</b></a> · 白模<br>
用三维白模、灰模预演机位运动、人物走位、遮挡和动作交接。只在复杂镜头需要连续空间验证时用。<br>
<sub>3D blocking with gray models to rehearse camera moves, staging, occlusion and hand-offs, for shots that need real space.</sub></td>
</tr>
<tr><td colspan="2"><b>生成</b> · <sub>Generate</sub></td></tr>
<tr>
<td width="96" align="center"><img src="assets/frames/image-prompt.svg" width="84" alt=""></td>
<td><a href="skills/image-prompt/SKILL.md"><b>image-prompt</b></a> · 生图<br>
把画面构思、参考图和保留项写成摄影或局部编辑指令，按要求出图。<br>
<sub>Translates visual intent into still-image or local editing instructions and generates images on request.</sub></td>
</tr>
<tr>
<td width="96" align="center"><img src="assets/frames/video-prompt.svg" width="84" alt=""></td>
<td><a href="skills/video-prompt/SKILL.md"><b>video-prompt</b></a> · 视频<br>
根据参考素材和目标模型编写视频生成提示词，处理关键帧、镜头衔接和生成偏差。<br>
<sub>Adapts prompts to reference material and the target model, including keyframes, continuity and corrections.</sub></td>
</tr>
<tr><td colspan="2"><b>检查和收尾</b> · <sub>Check &amp; finish</sub></td></tr>
<tr>
<td width="96" align="center"><img src="assets/frames/image-spec-check.svg" width="84" alt=""></td>
<td><a href="skills/image-spec-check/SKILL.md"><b>image-spec-check</b></a> · 核对<br>
核实图片的左右、持物、数量和局部变化，追踪多轮修改与成组一致性。<br>
<sub>Checks image details, local edits and consistency across revisions or batches.</sub></td>
</tr>
<tr>
<td width="96" align="center"><img src="assets/frames/post-production-sound.svg" width="84" alt=""></td>
<td><a href="skills/post-production-sound/SKILL.md"><b>post-production-sound</b></a> · 音效<br>
按画面设计声音事件，分层生成或挑选音效，再贴画混音；解决声音单薄、不对拍、切镜断声。<br>
<sub>Designs sound events from the picture, layers generated or picked effects, and mixes them tight to every cut.</sub></td>
</tr>
</table>

> 多场景、分批制作或跨会话续做时可用 long-video-workflow 跟踪素材和进度。单镜头可以直接处理。
>
> <sub>Use long-video-workflow to track assets and progress across scenes, batches or sessions. Skip it for a single shot.</sub>

<a id="install"></a>

## 安装 · Install

**让 AI 帮你装**：把这句话发给 Claude Code 或 Codex，按上表选择技能；只想装其中几个，就在后面写上名字。

```text
帮我安装这个仓库上表列出的七个技能：https://github.com/chipfighter/aigc-skills
```

<sub>Or in English: “Install the seven skills listed in the README of https://github.com/chipfighter/aigc-skills”. Add names to install only some.</sub>

本次维护范围为上表的七项。仓库中另有两个旧目录，安装时按表中名称选择。 <sub>Select the seven skills listed above. The repository also contains two older directories.</sub>

**手动装**：把 `skills/` 里要用的文件夹整个复制过去，然后重开一个会话。

| 客户端 · Client | 复制到 · Copy into |
|---|---|
| Claude Code | `~/.claude/skills/<名字>/` |
| Codex | `~/.agents/skills/<名字>/` |

<details>
<summary>给安装它的 AI · For the installing agent</summary>

只装 `skills/` 下的文件夹，每个都整个复制，里面的文件一个不落；仓库里其他东西不用装。未指定名称时只安装上表七项。目标位置已有同名文件夹时，先问用户是覆盖还是保留。装完提醒用户重开会话。

<sub>Install only the folders under `skills/`, each copied whole with every file inside; nothing else in the repo is needed. By default install only the seven skills in the table above. Ask before replacing a folder of the same name, and remind the user to start a new session.</sub>

</details>

## 需要什么 · Requirements

- 生图、生视频工具：用哪家都行，没有时技能会把提示词交给你自己去生成。<sub>Any image or video model; without one, you get the prompts.</sub>
- Python 3 和 Pillow：image-spec-check 拼核对图、video-prompt 画运镜路线时用；没有 Pillow 时退回 ffmpeg。<sub>Python 3 + Pillow for crop sheets and camera-path drawings.</sub>
- ffmpeg：抽帧看片、预览拼接。三维工具（如 Blender）：只有 white-model-animation 真做白模时需要。音频工具：post-production-sound 生成和混音时需要。<sub>ffmpeg; a 3D tool such as Blender for blocking; audio tools for sound.</sub>

## 同系列 · Series

- `01` **aigc-skills**（这里）— 把 AI 生图生视频，变成可以导演的事 · 7 个技能
- `02` [video-skills](https://github.com/chipfighter/video-skills) — 用代码做有风格的短视频 · 2 个技能
- `03` [design-skills](https://github.com/chipfighter/design-skills) — 界面和标志，先定方向再动手 · 2 个技能
- `04` [coding-skills](https://github.com/chipfighter/coding-skills) — 让编程 agent 守住工程的基本功 · 7 个技能

## 许可 · License

MIT，见 [LICENSE](LICENSE)。
