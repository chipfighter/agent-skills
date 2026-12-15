# 转场时序与合成

> 交接检查参考《俯仰观照》fy-code-animation 的 `recipes/transitions.md`（免费分享，禁止转卖）。

- 按实际切点和重叠范围检查信息何时可见，扣除遮挡、模糊或缩放造成的不可读时间。跨镜[字幕](chinese-type.md)与声音注意所属时间轴。
- `TransitionSeries` 的总时长要从各段时长之和扣除转场重叠，叠加层不扣时长。具体接口按项目版本查 `remotion-markup/transitions.md`。直接切镜只核对切点。
- 连续运动按前后镜的锚点、位置、方向、尺度和速度对照。轮廓变形检查路径顺序，遮罩检查与目标的相对位置。对齐圆形可用 video-reference-breakdown 的 `spot.mjs` 测中心和半径。
- [计算函数](../assets/remotion/rhythm-kit.tsx)里的 `lerpRect` 接收项目给定的进度，`zoomViewBox` 保持缩放中心的屏幕位置。多层变换注意坐标系，并按放大后的尺寸核对清晰度。
- 使用 GPU 效果时核对[渲染支持](footage-fx.md#本机可用的效果)。音画同步见[事件时间换算](timeline-cues-and-review.md)。
