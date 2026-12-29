import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "render_animated_diagram.py"


def load_renderer():
    spec = importlib.util.spec_from_file_location("render_animated_diagram", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RenderOutputChecksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.renderer = load_renderer()
        cls.spec = json.loads((ROOT / "assets" / "default-spec.json").read_text(encoding="utf-8"))

    def test_atlas_examples_and_static_defaults(self):
        r = self.renderer
        self.assertEqual(r.DEFAULT_FORMATS_BROWSER, "png,svg,excalidraw")
        self.assertEqual(r.DEFAULT_FORMATS_PILLOW, "png,excalidraw")
        self.assertEqual(r.STYLE_THEMES["neon"], r.STYLE_THEMES["default"])
        for name in ("skill", "handoff", "knowledge"):
            path = ROOT / "assets" / "examples" / f"atlas-{name}.json"
            spec = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(spec["evidence"])
            report = r.validate_spec(spec)
            self.assertTrue(report["ok"], report)
            self.assertFalse(report["warnings"], report)
            for check in r.graph_layout_checks(spec):
                self.assertTrue(check["ok"], check)

    def test_generated_outputs_pass_contract_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.renderer.write_outputs(self.spec, Path(tmp), "sample")

            checks = self.renderer.check_outputs(result, self.spec)

        self.assertTrue(checks["ok"], checks)

    def test_contract_checks_report_invalid_excalidraw_font(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.renderer.write_outputs(self.spec, Path(tmp), "sample")
            excalidraw_path = Path(result["excalidraw"])
            excalidraw = json.loads(excalidraw_path.read_text(encoding="utf-8"))
            first_text = next(element for element in excalidraw["elements"] if element["type"] == "text")
            first_text["fontFamily"] = 1
            excalidraw_path.write_text(json.dumps(excalidraw), encoding="utf-8")

            checks = self.renderer.check_outputs(result, self.spec)

        self.assertFalse(checks["ok"])
        font_check = next(check for check in checks["checks"] if check["name"] == "excalidraw_text_font_family")
        self.assertFalse(font_check["ok"])


if __name__ == "__main__":
    unittest.main()
