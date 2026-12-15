/** offsetSec 是第 0 拍的时间（秒）。拍号可带小数，换算到最终帧号时才取整。 */
export const makeBeat = (bpm: number, fps: number, offsetSec = 0) => {
  const beatFrames = (60 / bpm) * fps;
  return {
    beatFrames,
    bf: (b: number) => Math.round(offsetSec * fps + b * beatFrames),
  };
};

/**
 * 将音效文件中 cueSec 秒处的起音或峰值对齐到时间轴的 atSec 秒。
 * from 是入轨帧号。若需在片头前开始播放，trimBefore 给出要裁掉的素材帧数。
 */
export const sfxOffset = (atSec: number, cueSec: number, fps: number) => {
  const start = Math.round((atSec - cueSec) * fps);
  return { from: Math.max(0, start), trimBefore: Math.max(0, -start) };
};

export type Rect = { x: number; y: number; w: number; h: number };

export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** 进度由调用方给出，0 对应起点，1 对应终点，超出区间时外推。 */
export const lerpRect = (from: Rect, to: Rect, progress: number): Rect => ({
  x: lerp(from.x, to.x, progress),
  y: lerp(from.y, to.y, progress),
  w: lerp(from.w, to.w, progress),
  h: lerp(from.h, to.h, progress),
});

/** 从 SVG 的初始 viewBox「0 0 W H」缩放 s 倍（s > 0），保持 (cx, cy) 的屏幕位置。 */
export const zoomViewBox = (cx: number, cy: number, s: number, W: number, H: number) =>
  `${cx - cx / s} ${cy - cy / s} ${W / s} ${H / s}`;
