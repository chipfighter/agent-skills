import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(new URL("../../skills/video-style-recipes/scripts/remotion-lint.mjs", import.meta.url));

function check(ext, source, expected, dependencies) {
  const dir = mkdtempSync(join(tmpdir(), "remotion-lint-"));
  try {
    writeFileSync(join(dir, `Scene.${ext}`), source);
    if (dependencies) writeFileSync(join(dir, "package.json"), JSON.stringify({ dependencies }));
    const { error, status, stdout, stderr } = spawnSync(process.execPath, [script], { cwd: dir, encoding: "utf8" });
    if (error) throw error;
    assert.equal(stderr, "");
    const hits = [...stdout.matchAll(/^\s*(\d+)\s+(ERROR|WARN)\s+([\w-]+)/gm)];
    assert.deepEqual(hits.map((m) => m.slice(1).join(" ")), expected, stdout);
    assert.equal(status, expected.some((s) => s.includes(" ERROR ")) ? 1 : 0);
    return stdout;
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

test("Tailwind none utilities disable motion even with variants or important modifiers", () => {
  check("tsx", `<div className="animate-none transition-none hover:animate-none md:focus:transition-none"/>
<div class="!animate-none motion-reduce:transition-none!"/>
<div className={ok ? 'md:!transition-none' : 'animate-none!'}/>`, []);
});

test("real utilities still fail, including mixed and important classes", () => {
  const out = check("tsx", `<div className="animate-none md:animate-spin transition-none hover:transition-colors"/>
<div className={ok ? '!animate-pulse' : 'motion-safe:transition!'}/>`, [
    "1 ERROR tailwind-animation", "2 ERROR tailwind-animation",
  ]);
  assert.doesNotMatch(out, /animate-none|transition-none/);
  assert.match(out, /animate-spin transition-colors/);
  assert.match(out, /animate-pulse transition\b/);
});

test("explicit CSS and JSX resets do not run an animation", () => {
  check("css", ".a{animation: none; transition: none !important} .b{animation-name:none !important}", []);
  check("tsx", "const off = {animationName: 'none', transition: 'none'};", []);
});

test("paused CSS suppresses only its own declarations and referenced keyframes", () => {
  check("css", `@keyframes pinned { to { opacity: 1 } }
@keyframes free { to { opacity: 0 } }
.still {
  animation: 2s linear pinned;
  animation-play-state: paused;
  animation-delay: calc(-1s * var(--frame));
}
.moving { animation: free 1s; }`, [
    "2 ERROR css-animation", "5 WARN css-animation-pinned", "8 ERROR css-animation",
  ]);
});

test("nested scopes and adjacent rules on the same line stay separate", () => {
  check("scss", `.still { animation-play-state: paused;
  .child { animation: free 1s; }
  animation-name: pinned;
} .moving { animation: pinned 3s; }
.other { animation-play-state: paused; } .next { animation-duration: 1s; }`, [
    "1 WARN css-animation-pinned", "2 ERROR css-animation", "4 ERROR css-animation",
    "5 WARN css-animation-pinned", "5 ERROR css-animation",
  ]);
});

test("sharing a keyframe name with a paused rule does not hide live use", () => {
  check("css", `@keyframes spin {}
.still { animation: spin 2s; animation-play-state: paused; }
.moving { animation-name: spin; }`, [
    "1 ERROR css-animation", "2 WARN css-animation-pinned", "3 ERROR css-animation",
  ]);
});

test("a frame-pinned JSX style with matching keyframes is WARN only", () => {
  check("tsx", `const css = \`@keyframes swing { to { opacity: 1 } }\`;
<div style={{
  animation: 'swing 2s ease',
  animationDelay: \`-\${frame / fps}s\`,
  animationPlayState: 'paused',
}}/>`, ["5 WARN css-animation-pinned"]);
});

test("nested JS objects, string braces and unrelated keyframes do not share play state", () => {
  check("ts", `const css = \`@keyframes spin {} @keyframes swing {}\`;
const styles = {
  moving: { animation: "spin 1s" },
  still: { animationPlayState: "paused", content: "}",
    animationName: 'swing', animationDuration: '3s' },
  next: { animationDuration: '2s' },
};`, ["1 ERROR css-animation", "3 ERROR css-animation", "4 WARN css-animation-pinned", "6 ERROR css-animation"]);
});

test("embedded CSS and JS objects have distinct scopes", () => {
  check("tsx", `const css = \`
  .a { animation: hold 1s; animation-play-state: paused; }
  .b { animation: move 1s; }
\`;
const style = { animation: 'move 2s' };`, [
    "2 WARN css-animation-pinned", "3 ERROR css-animation", "5 ERROR css-animation",
  ]);
});

test("ordinary strings and comments cannot introduce declarations or pause an object", () => {
  check("tsx", `const message = "animation: demo";
const style = { text: "animationPlayState: 'paused'", animation: 'move 1s' };
const css = \`.a { /* animation-play-state: paused; */ animation: move 1s; }\`;`,
    ["2 ERROR css-animation", "3 ERROR css-animation"]);
});

test("multiple static names, timing functions and last play state", () => {
  check("css", `@keyframes rise {}
@keyframes fade {}
@keyframes other {}
.a { animation: 1s steps(10, end) rise, fade 1s; animation-play-state: paused !important; }
.b { animation-play-state: paused; animation-play-state: running; animation: other 2s; }`,
    ["3 ERROR css-animation", "4 WARN css-animation-pinned", "5 ERROR css-animation"]);
});

test("comments, ignores and independent checks keep their behavior", () => {
  check("js", `// animationPlayState: 'paused'
const a = { animation: 'move 2s' };
// remotion-lint-ignore
const b = { animation: 'move 2s' };
const c = { animationPlayState: 'paused' }; // remotion-lint-ignore

Math.random();
const d = { transition: 'opacity 2s' };`, ["2 ERROR css-animation", "7 ERROR random", "8 ERROR css-transition"]);
});

test("frame, clock, interpolation and 3D checks remain independent of paused styles", () => {
  check("tsx", `import {useFrame} from '@react-three/fiber';
const held = { animationPlayState: 'paused' };
const angle = useCurrentFrame() / fps;
Date.now();
useFrame(() => {});
interpolate(frame, [15, 3], [0, 1], {extrapolateLeft:'clamp', extrapolateRight:'clamp'});
interpolate(frame, [0, 15], [0, 1]);`, [
    "2 WARN css-animation-pinned", "4 ERROR clock", "5 ERROR r3f-useFrame",
    "6 ERROR interpolate-range", "7 WARN interpolate-clamp",
  ]);
});

test("Remotion package versions still report warnings and mismatches", () => {
  check("ts", "", [], { remotion: "4.0.545", "@remotion/media": "4.0.545" });
  check("ts", "", ["1 WARN version-caret", "1 ERROR version-mismatch"], {
    remotion: "^4.0.545", "@remotion/media": "4.0.539",
  });
});
