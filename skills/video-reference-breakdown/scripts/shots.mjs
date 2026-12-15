// 逐镜头拆解底稿：按硬切把视频分成镜头，每镜取开头、中间、结尾三帧，量影调、冷暖、主色和镜内变化，
// 出镜头底表（时间码全部来自检测结果）和每镜一行的拼图。景别、角度、运镜、光线按需看帧补充。
// 用法：node shots.mjs <视频> [--from 秒] [--to 秒] [--min 0.3] [--no-crop] [--rows 12]
// 每次在视频旁新建 <名字>_shots-XXXXXX/，内含 <名字>_shots/（单帧）、同名 JSON、Markdown 和拼图。
import { constants, copyFileSync, mkdirSync, mkdtempSync, rmdirSync, unlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { detectCrop, ensureFont, ff, ffRaw, parseArgs, probe, scenes, splitPath } from "./common.mjs";

const { pos, opt } = parseArgs(process.argv.slice(2));
if (!pos.length) {
  console.log("用法：node shots.mjs <视频> [--from 秒] [--to 秒] [--min 0.3] [--no-crop] [--rows 12]");
  process.exit(1);
}
const { abs, dir: inputDir, name, file } = splitPath(pos[0]);
const info = probe(abs);
const crop = opt["no-crop"] ? null : detectCrop(inputDir, abs, info);
const from = Number(opt.from || 0);
const to = Math.min(info.dur, Number(opt.to || info.dur));
const minShot = Number(opt.min || 0.3);
const rowsPerSheet = Number(opt.rows || 12);
if (!Number.isSafeInteger(rowsPerSheet) || rowsPerSheet < 1) throw new Error("--rows 必须是正整数");
const r2 = (x) => Math.round(x * 100) / 100;

// 1. 镜头边界：检测到的硬切；短于 --min 的闪帧并进前一镜
// 原子创建本次输出目录。ffmpeg 只用绝对路径读原片，字体、场景分数和拼图中间帧都放在本次目录。
const base = `${name}_shots`;
const dir = mkdtempSync(join(inputDir, `${base}-`));
console.log(`output: ${dir}`);
const scratch = join(dir, "tmp");
mkdirSync(scratch);
const sc = scenes(scratch, abs, "input", info, crop);
const bounds = [from, ...sc.cuts.filter((c) => c > from + 1e-3 && c < to - 1e-3), to];
const shots = [];
for (let i = 0; i < bounds.length - 1; i++) {
  const [a, b] = [bounds[i], bounds[i + 1]];
  if (shots.length && b - a < minShot) shots[shots.length - 1].out = b;
  else shots.push({ in: a, out: b });
}

// 2. 每镜取帧：开头、中间、结尾；超过 4 秒的镜头另取 1/4、3/4 两帧，看慢推、慢摇
const fdir = join(dir, base);
mkdirSync(fdir);
const font = ensureFont(scratch);
const portrait = (crop ? Number(crop.split(":")[1]) > Number(crop.split(":")[0]) : info.h > info.w);
const tw = portrait ? 220 : 400;
const vf = (label) =>
  [
    crop ? `crop=${crop}` : null,
    `scale=${tw}:-2`,
    font ? `drawtext=fontfile=${font}:text='${label}':x=4:y=4:fontsize=${portrait ? 13 : 16}:fontcolor=white:box=1:boxcolor=black@0.7` : null,
  ]
    .filter(Boolean)
    .join(",");
const grab = (t, out, label) =>
  ff(scratch, ["-v", "error", "-n", "-ss", t.toFixed(3), "-i", abs, "-frames:v", "1", "-vf", vf(label), "-q:v", "3", "-update", "1", out]);

const sheetFrame = (i) => join(scratch, `${String(i).padStart(4, "0")}.jpg`);
let sheetIdx = 0;
shots.forEach((s, i) => {
  s.id = `S${String(i + 1).padStart(2, "0")}`;
  s.dur = s.out - s.in;
  const pad = Math.min(0.2, s.dur * 0.15);
  const pts = { a: s.in + pad, m: s.in + s.dur / 2, z: s.out - pad };
  if (s.dur > 4) Object.assign(pts, { q1: s.in + s.dur / 4, q3: s.in + (3 * s.dur) / 4 });
  s.frames = {};
  for (const [k, t] of Object.entries(pts)) {
    const f = `${s.id}_${k}.jpg`;
    grab(t, join(fdir, f), `${s.id} ${k} ${t.toFixed(2)}s`);
    s.frames[k] = { t: r2(t), file: `${base}/${f}` };
  }
  for (const k of ["a", "m", "z"]) {
    copyFileSync(join(dir, s.frames[k].file), sheetFrame(++sheetIdx), constants.COPYFILE_EXCL);
  }
});

// 3. 每镜量化：在镜头范围内每秒 4 帧、缩到 96 宽读像素
function measure(s) {
  const t0 = s.in + Math.min(0.05, s.dur / 4);
  const len = Math.max(0.05, s.dur - 2 * Math.min(0.05, s.dur / 4));
  // 固定缩成 96×64：只做统计，比例变形不影响亮度、颜色和首尾对比
  const chain = [crop ? `crop=${crop}` : null, "fps=4", "scale=96:64"].filter(Boolean).join(",");
  const buf = ffRaw(dir, ["-ss", t0.toFixed(3), "-t", len.toFixed(3), "-i", abs, "-vf", chain, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]);
  const FB = 96 * 64 * 3;
  const nf = Math.floor(buf.length / FB);
  // 开头、中间、结尾三帧两两比（按像素的 RGB 差，除以这一镜的平均亮度，暗片也灵敏），取最大
  const frameDiff = (p, q) => {
    let d = 0;
    let l = 0;
    for (let i = 0; i < FB; i++) {
      d += Math.abs(buf[p * FB + i] - buf[q * FB + i]);
      l += buf[p * FB + i] + buf[q * FB + i];
    }
    return (100 * d) / Math.max(1, l / 2);
  };
  let endDiff = 0;
  if (nf >= 2) {
    const mid = Math.floor((nf - 1) / 2);
    endDiff = Math.max(frameDiff(0, nf - 1), frameDiff(0, mid), frameDiff(mid, nf - 1));
  }
  const lums = [];
  const bins = new Map();
  let sat = 0;
  let warm = 0;
  for (let i = 0; i + 2 < buf.length; i += 3) {
    const [r, g, b] = [buf[i], buf[i + 1], buf[i + 2]];
    const mx = Math.max(r, g, b);
    sat += mx ? (mx - Math.min(r, g, b)) / mx : 0;
    warm += r - b;
    lums.push(0.2126 * r + 0.7152 * g + 0.0722 * b);
    const key = (r >> 5) * 64 + (g >> 5) * 8 + (b >> 5);
    const e = bins.get(key) || { c: 0, r: 0, g: 0, b: 0 };
    e.c++;
    e.r += r;
    e.g += g;
    e.b += b;
    bins.set(key, e);
  }
  const n = Math.max(1, lums.length);
  const sorted = Float64Array.from(lums).sort();
  const pct = (p) => sorted[Math.min(sorted.length - 1, Math.floor(p * sorted.length))] ?? 0;
  const mean = lums.reduce((a, b) => a + b, 0) / n;
  const hex = (e) => `#${[e.r, e.g, e.b].map((q) => Math.round(q / e.c).toString(16).padStart(2, "0")).join("")}`;
  const inShot = sc.scores.filter((x) => x.t > s.in + 0.05 && x.t < s.out - 0.05);
  return {
    lumMean: Math.round(mean),
    lumP5: Math.round(pct(0.05)),
    lumP95: Math.round(pct(0.95)),
    contrast: Math.round(pct(0.95) - pct(0.05)),
    darkPct: Math.round((100 * lums.filter((l) => l < 40).length) / n),
    brightPct: Math.round((100 * lums.filter((l) => l > 215).length) / n),
    sat: r2(sat / n),
    warmth: Math.round(warm / n),
    palette: [...bins.values()]
      .sort((a, b) => b.c - a.c)
      .slice(0, 3)
      .map((e) => `${hex(e)} ${Math.round((100 * e.c) / n)}%`),
    change: r2((100 * inShot.reduce((a, x) => a + x.s, 0)) / Math.max(1, inShot.length)),
    endDiff: Math.round(endDiff),
    // 开头、中间、结尾差得多：可能藏着渐变、遮挡转场，也可能只是大幅运镜，脚本分不开，要看逐帧条确认。
    // 阈值 70 来自《青玉案·元夕》实测：静止镜头约 3，手部小动作 20–55，渐变转场和大幅运镜都在 74–90，渐黑可到 200。
    flag: endDiff > 70 ? "画面变化大" : "",
  };
}
for (const s of shots) Object.assign(s, measure(s));

// 4. 拼图：每镜一行（开头、中间、结尾），每张最多 --rows 镜
const sheets = [];
for (let k = 0; k * rowsPerSheet < shots.length; k++) {
  const rows = Math.min(rowsPerSheet, shots.length - k * rowsPerSheet);
  const out = `${base}_sheet${k + 1}.png`;
  ff(scratch, [
    "-v", "error", "-n", "-start_number", String(k * rowsPerSheet * 3 + 1), "-i", "%04d.jpg",
    "-vf", `tile=3x${rows}:padding=4:color=white`, "-frames:v", "1", "-update", "1", join(dir, out),
  ]);
  sheets.push(out);
}
for (let i = 1; i <= sheetIdx; i++) unlinkSync(sheetFrame(i));
if (font) unlinkSync(join(scratch, font));
unlinkSync(join(scratch, "input_scene.txt"));
rmdirSync(scratch);

// 5. 底表和 JSON
const key = (l) => (l < 85 ? "低调" : l > 170 ? "高调" : "中调");
const temp = (w) => (w > 12 ? "暖" : w < -12 ? "冷" : "中性");
const sum = shots.reduce((a, s) => a + s.dur, 0);
const md = [
  `# ${file} 镜头底表`,
  "",
  [
    `[原片](<../${encodeURIComponent(file)}>)`,
    `[单帧](<${encodeURIComponent(base)}/>)`,
    `[JSON](<${encodeURIComponent(base)}.json>)`,
    ...sheets.map((s, i) => `[拼图 ${i + 1}](<${encodeURIComponent(s)}>)`),
  ].join(" · "),
  "",
  `范围 ${r2(from)}–${r2(to)} 秒，${shots.length} 个镜头，平均 ${r2(sum / shots.length)} 秒。硬切检测可能漏掉渐变和遮挡转场，需看帧确认。`,
  "",
  "镜号至提示由脚本生成。看帧后按需补充相关列，推断请注明依据。",
  "",
  "| 镜号 | 入点 | 出点 | 时长 | 影调（亮度/反差） | 冷暖 | 主色 | 镜内变化 | 提示 | 景别 | 角度 | 运镜 | 人物与构图 | 光线 | 画面内容 | 推断 |",
  "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
  ...shots.map(
    (s) =>
      `| ${s.id} | ${s.in.toFixed(2)} | ${s.out.toFixed(2)} | ${s.dur.toFixed(2)} | ${key(s.lumMean)} ${s.lumMean}/${s.contrast} | ${temp(s.warmth)} ${s.warmth} | ${s.palette.map((p) => p.split(" ")[0]).join(" ")} | ${s.change} | ${s.flag} |  |  |  |  |  |  |  |`,
  ),
  "",
];
writeFileSync(join(dir, `${base}.md`), md.join("\n"), { flag: "wx" });
const result = {
  file,
  source: `../${file}`,
  size: `${info.w}x${info.h}`,
  fps: r2(info.fps),
  contentCrop: crop || "none",
  range: [r2(from), r2(to)],
  shots: shots.length,
  avgShotSec: r2(sum / shots.length),
  durationCheck: `${r2(sum)} / ${r2(to - from)}`,
  list: shots.map(({ id, in: a, out: b, dur, frames, ...m }) => ({ id, in: r2(a), out: r2(b), dur: r2(dur), ...m, frames })),
};
writeFileSync(join(dir, `${base}.json`), JSON.stringify(result, null, 2), { flag: "wx" });
console.log(`${file}: ${shots.length} shots, avg ${result.avgShotSec}s, durations ${result.durationCheck}`);
for (const s of result.list)
  console.log(`${s.id} ${s.in}-${s.out} (${s.dur}s) lum ${s.lumMean}/${s.contrast} warm ${s.warmth} change ${s.change} endDiff ${s.endDiff} ${s.flag} ${s.palette.join(", ")}`);
for (const item of [`${base}.md`, `${base}.json`, base, ...sheets]) console.log(`wrote ${join(dir, item)}`);
