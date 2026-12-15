// node --test tests/video-reference-breakdown/shots.test.mjs
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(new URL("../../skills/video-reference-breakdown/scripts/shots.mjs", import.meta.url));
const name = "样片 [1] #50%03d";
const base = `${name}_shots`;

function fixture(t) {
  const dir = mkdtempSync(join(tmpdir(), "shots-test-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  execFileSync("ffmpeg", [
    "-v", "error", "-n", "-f", "lavfi", "-i", "color=white:s=128x96:r=24:d=1,drawbox=c=0x404040:t=fill:enable='gte(t,0.5)'",
    "-c:v", "mpeg4", `${name}.mp4`,
  ], { cwd: dir });
  return dir;
}

// 旧文件既不能改内容，也不能用相同内容重写。
function run(dir, file, ...args) {
  const before = readdirSync(dir);
  const files = readdirSync(dir, { recursive: true }).map((f) => join(dir, f)).filter((p) => statSync(p).isFile());
  const snapshot = () => files.map((p) => [statSync(p).mtimeMs, readFileSync(p)]);
  const original = snapshot();
  const log = execFileSync(process.execPath, [script, file, ...args], { cwd: dir, encoding: "utf8" });
  assert.deepEqual(snapshot(), original);
  const added = readdirSync(dir).filter((f) => !before.includes(f));
  assert.equal(added.length, 1);
  assert.ok(added[0].startsWith(`${base}-`));
  const out = join(dir, added[0]);
  assert.ok(log.includes(`output: ${out}`));
  const result = JSON.parse(readFileSync(join(out, `${base}.json`), "utf8"));
  assert.equal(result.file, file);
  assert.equal(resolve(out, result.source), join(dir, file));
  for (const shot of result.list) {
    for (const frame of Object.values(shot.frames)) assert.ok(statSync(join(out, frame.file)).size > 0);
  }
  const md = readFileSync(join(out, `${base}.md`), "utf8");
  assert.ok(md.includes(`[原片](<../${encodeURIComponent(file)}>)`));
  for (const item of readdirSync(out)) {
    assert.ok(log.includes(`wrote ${join(out, item)}`));
    if (!item.endsWith(".md")) assert.ok(md.includes(`(<${encodeURIComponent(item)}${item === base ? "/" : ""}>)`));
  }
  return out;
}

test("保留旧目录、人工补写的表格、场景分数和字体，同名异扩展视频各有独立输出", (t) => {
  const dir = fixture(t);
  execFileSync("ffmpeg", ["-v", "error", "-n", "-i", `${name}.mp4`, "-c", "copy", `${name}.mov`], { cwd: dir });
  mkdirSync(join(dir, base));
  for (const item of [`${base}/S01_a.jpg`, `${base}.json`, `${base}.md`, `${base}_sheet1.png`, `${name}_scene.txt`, "_font.ttf"]) {
    writeFileSync(join(dir, item), "保留原件");
  }
  const first = run(dir, `${name}.mp4`, "--rows", "1");
  assert.ok(statSync(join(first, `${base}_sheet2.png`)).size > 0);
  writeFileSync(join(first, `${base}.md`), "人工补写");
  run(dir, `${name}.mp4`, "--from", "0", "--to", "0.5", "--no-crop");
  run(dir, `${name}.mov`);
});

test("旧帧目录名已被普通文件占用时仍可输出，不在输入旁留下临时文件", (t) => {
  const dir = fixture(t);
  writeFileSync(join(dir, base), "普通文件");
  run(dir, `${name}.mp4`);
});
