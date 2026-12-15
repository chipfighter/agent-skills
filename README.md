# Agent Skills

[简体中文](README_CN.md)　·　[Install](#install)　·　[Generation](#generation)　·　[Video](#video)　·　[Design](#design)　·　[Engineering](#engineering)

**18 skills for Claude Code, Codex and Antigravity.** Turn a reference clip into a shot list, check a sheet of icons, or track down a bug that keeps coming back. The skill instructions are in Chinese.

## Install

Choose a skill below. This [Skills CLI](https://github.com/vercel-labs/skills) command installs the icon and logo tools.

```sh
npx skills add chipfighter/agent-skills --skill logo-image-assist
```

[Manual installation and dependencies](#setup) · [All skill folders](skills/)

## 15 icons in, 14 files out. What went missing?

> Split this sheet into transparent PNGs. Show me which icons need a closer look.

![A test grid, eight transparent exports and three warnings. Cell 07 lost the gear, cell 10 is undersized, and cell 11 touches its neighbor.](assets/icon-check-en.png)

The gear in cell 07 nearly matched the background. [The splitter](skills/logo-image-assist/scripts/icon_sheet.py) removed it along with the gray and flagged the missing icon in its report. Seven cells needed review.

<details>
<summary>Reproduce this run with the included test sheet</summary>

Use Python with Pillow and NumPy. Run these commands from the root of a clean checkout.

```sh
python tests/icon-sheet/make_sheets.py input
python skills/logo-image-assist/scripts/icon_sheet.py input/sheet-line-4x4.png --out line --count 15 --palette "#2B2B2B,#9CC3F5" --names "check,search,home,star,heart,cloud,gear,bookmark,shield,square,bell,calendar,leaf,sparkle,mail"
```

The [test generator](tests/icon-sheet/make_sheets.py) deliberately adds edge cases. Inspect `line/qa.png` and `line/report.json` before using the exports. A flag is a request for visual review.

</details>

## Generation

| I want to… | Skill |
| --- | --- |
| Turn an idea into shots and check the framing | [storyboard-preview](skills/storyboard-preview/SKILL.md) |
| Preserve a subject or change one region of an image | [image-prompt](skills/image-prompt/SKILL.md) |
| Describe motion, keyframes and continuity across shots | [video-prompt](skills/video-prompt/SKILL.md) |
| Rehearse camera moves, blocking and occlusion in 3D | [white-model-animation](skills/white-model-animation/SKILL.md) |
| Check small details and unintended changes across image revisions | [image-spec-check](skills/image-spec-check/SKILL.md) |
| Track assets and revisions across scenes and sessions | [long-video-workflow](skills/long-video-workflow/SKILL.md) |
| Align Foley, ambience and sound effects with picture | [post-production-sound](skills/post-production-sound/SKILL.md) |

## Video

| I want to… | Skill |
| --- | --- |
| Measure cuts, beats and movement in a reference video | [video-reference-breakdown](skills/video-reference-breakdown/SKILL.md) |
| Check Remotion frame timing, type, transitions and audio sync | [video-style-recipes](skills/video-style-recipes/SKILL.md) |

Try asking your agent to find the cut closest to the first downbeat, show the two frames around it and measure the gap in milliseconds.

**A quick diagnostic.** If a title fades correctly in the browser but drifts during rendering, run `node skills/video-style-recipes/scripts/remotion-lint.mjs <project>`. On a test rule containing `transition: opacity 300ms ease`, the [checker](skills/video-style-recipes/scripts/remotion-lint.mjs) reported `css-transition`. Drive the opacity from the frame number and check the rendered frames.

## Design

| I want to… | Skill |
| --- | --- |
| Check a working interface across viewport sizes and interaction states | [ui-design-direction](skills/ui-design-direction/SKILL.md) |
| Split an icon sheet, trace a mark or compare a rebuilt SVG to its source | [logo-image-assist](skills/logo-image-assist/SKILL.md) |

## Engineering

| I want to… | Skill |
| --- | --- |
| Resolve a requirement that could change what gets built | [spec-grill](skills/spec-grill/SKILL.md) |
| Write a regression test that catches the original failure | [test-first](skills/test-first/SKILL.md) |
| Reproduce an intermittent bug and isolate its cause | [bug-diagnosis](skills/bug-diagnosis/SKILL.md) |
| Review module boundaries and the cost of changing them | [arch-review](skills/arch-review/SKILL.md) |
| Hand off a change that spans multiple modules | [engineering-autonomy](skills/engineering-autonomy/SKILL.md) |
| Turn feedback into a rule only when the evidence supports it | [session-retro](skills/session-retro/SKILL.md) |
| Write shorter agent instructions and test when they trigger | [agent-doc-writing](skills/agent-doc-writing/SKILL.md) |

## Setup

To install manually, copy the **whole folder** for each selected skill, including any scripts and references. Start a new session after installing.

| Client | Personal skill directory |
| --- | --- |
| Claude Code | `~/.claude/skills/` |
| Codex | `~/.agents/skills/` |
| Antigravity | `~/.gemini/config/skills/` |

The example above uses `~/.claude/skills/logo-image-assist/SKILL.md` in Claude Code. Some references point to a sibling skill. Install it alongside the first one if you need that workflow.

- **Video analysis** uses FFmpeg, ffprobe and Node.js. The Python measurements use NumPy. Use Node.js 22+ for the browser tooling.
- **Image and interface checks** may need Pillow, NumPy, Chrome or Edge. See the selected skill for optional font and SVG dependencies. On Windows, use `py -3.12` in place of `python` if needed.
- **Generation** requires a model or service of your choice. The prompt skills work without generating media.

## License

[MIT](LICENSE) covers the original work. See the [motion analysis license](skills/video-reference-breakdown/scripts/motion-qa/LICENSE), [Remotion checker credits](skills/video-style-recipes/scripts/THIRD_PARTY.md) and the notices in [agent-doc-writing](skills/agent-doc-writing/THIRD_PARTY.md), [arch-review](skills/arch-review/THIRD_PARTY.md), [bug-diagnosis](skills/bug-diagnosis/THIRD_PARTY.md), [spec-grill](skills/spec-grill/THIRD_PARTY.md) and [test-first](skills/test-first/THIRD_PARTY.md).

The [Chinese typography](skills/video-style-recipes/references/chinese-type.md) and [transition](skills/video-style-recipes/references/transitions.md) notes adapt methods from fy-code-animation by 俯仰观照. The author permits free sharing and prohibits resale of those materials.
