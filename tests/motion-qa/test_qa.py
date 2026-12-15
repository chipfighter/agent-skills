"""Run with py -3.12 -X utf8 -B tests/motion-qa/test_qa.py. No external tools or packages."""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


SCRIPT = Path(__file__).resolve().parents[2] / "skills/video-reference-breakdown/scripts/motion-qa/qa.py"
spec = importlib.util.spec_from_file_location("qa", SCRIPT)
qa = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, numpy=Mock()), patch.object(sys, "path", sys.path.copy()), patch.object(sys, "dont_write_bytecode", True):
    spec.loader.exec_module(qa)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.info = dict(width=640, height=360, duration=8, fps=30, video_codec="h264",
                         pix_fmt="yuv420p", has_audio=False, audio_codec=None)
        self.motion = Mock()
        self.motion.analyze.return_value = (
            {"帧率": 30, "动作用时_中位秒": None, "明显动作_面积%": 5, "镜头在动_占比%": 45},
            {"t": [0.1], "act_area": [0.2]}, [])
        self.motion.repeats.return_value = {"画面重播_占比%": 0}
        self.motion.parse_sections.return_value = []
        self.mock = {
            "probe": Mock(return_value=self.info),
            "video_scan": Mock(return_value=([], [], [])),
            "spike_cuts": Mock(return_value=[]),
            "compose_scan": Mock(return_value=None),
            "sheet": Mock(return_value="preview.jpg"),
            "audio_scan": Mock(),
            "beat_check": Mock(),
            "tool": Mock(return_value="ffmpeg"),
            "run": Mock(return_value=SimpleNamespace(returncode=1)),
        }

    def report(self, *args, code=0):
        with tempfile.TemporaryDirectory() as out, patch.multiple(qa, **self.mock), \
                patch.dict(sys.modules, motion=self.motion), patch.object(sys, "path", sys.path.copy()), \
                patch.object(sys, "argv", ["qa.py", str(SCRIPT), "--out", out, *args]), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(SystemExit) as caught:
                qa.main()
            self.assertEqual(caught.exception.code, code)
            result = json.loads((Path(out) / "qa_report.json").read_text(encoding="utf-8"))
        self.assertIn(result["verdict"], output.getvalue())
        self.assertNotIn("全部通过", result["verdict"])
        self.assertEqual(sum(result["counts"].values()), len(result["items"]))
        for status, count in result["counts"].items():
            self.assertEqual(count, sum(item["status"] == status for item in result["items"]))
            if count:
                self.assertIn(f"{count} 项{status}", result["verdict"])
        self.status = {item["item"]: item["status"] for item in result["items"]}
        return result

    def test_missing_manual_style_and_hard_failure_coexist(self):
        result = self.report("--style", "mv", "--expect-size", "1920x1080", code=2)
        self.assertEqual(self.status["尺寸"], "不通过")
        self.assertEqual(self.status["动作用时"], "缺测")
        self.assertEqual(self.status["动作快不快"], "缺测")
        self.assertEqual(self.status["逐帧条_开头"], "缺测")
        self.assertEqual(self.status["同屏几样在动"], "待人工复核")
        self.assertEqual(self.status["在动的面积"], "警告")
        self.assertEqual(self.status["镜头在动"], "通过")
        self.assertNotIn("白闪", str(result["items"]))
        self.assertNotIn("返工", str(result["items"]))

    def test_skips_preserve_measured_values(self):
        self.mock["compose_scan"].return_value = dict(empty_share=0.9, layout_sim=0.8, adjacent_sim=0.95)
        result = self.report("--skip-motion", "--fixed-layout", "--allow-solid-bg")
        for name in ("画面空不空", "构图变化", "每秒变化", "动态检查", "音频"):
            self.assertEqual(self.status[name], "跳过")
        self.assertEqual(result["compose"]["layout_sim"], 0.8)
        self.assertEqual(result["compose"]["empty_share_raw"], 0.9)
        self.assertEqual(result["counts"]["不通过"], 0)

    def test_generated_previews_still_need_manual_review(self):
        def render(command):
            Path(command[-1]).write_bytes(b"preview")
            return SimpleNamespace(returncode=0)
        self.mock["run"].side_effect = render
        self.report("--style", "mv")
        self.assertEqual(self.status["同屏几样在动"], "待人工复核")
        self.assertNotIn("逐帧条_开头", self.status)

    def test_no_continuous_frames_cannot_pass_as_static_camera(self):
        summary = self.motion.analyze.return_value[0]
        summary.update({"分析帧数": 2, "硬切": 1, "镜头在动_占比%": 0})
        self.report()
        self.assertEqual(self.status["动态检查"], "缺测")
        self.assertNotIn("镜头在动", self.status)

    def test_missing_section_does_not_fall_back_to_whole_video(self):
        self.motion.parse_sections.return_value = [(0, 0.1, "mv")]
        self.motion.section.return_value = None
        self.report("--sections", "0-0.1:mv")
        self.assertEqual(self.status["分段动态 [0–0.1 秒·mv]"], "缺测")
        self.assertNotIn("镜头在动", self.status)

    def test_scan_failure_does_not_clear_black_frames_or_cuts(self):
        del self.mock["video_scan"]  # Exercise the ffmpeg return code check.
        self.mock["run"].return_value = SimpleNamespace(returncode=1, stderr="decode failed")
        self.mock["compose_scan"].side_effect = RuntimeError("decode failed")
        self.info["has_audio"] = True
        self.mock["audio_scan"].return_value = {"ok": False, "error": "decode failed"}
        self.report("--skip-motion")
        for name in ("黑帧", "冻帧", "硬切点", "每秒变化", "音频测量", "卡拍"):
            self.assertEqual(self.status[name], "缺测")

    def test_sfx_review_and_missing_peak(self):
        self.info["has_audio"] = True
        self.mock["audio_scan"].return_value = dict(silence_ratio=0.97, lufs=-29, true_peak=None)
        self.report("--skip-motion", "--no-music", "--no-voice", "--sfx")
        self.assertEqual(self.status["响度"], "待人工复核")
        self.assertEqual(self.status["静音"], "待人工复核")
        self.assertEqual(self.status["真峰值"], "缺测")
        self.assertEqual(self.status["卡拍"], "跳过")


if __name__ == "__main__":
    unittest.main()
