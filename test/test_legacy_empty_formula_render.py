import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("scene_file,scene_class", [
    ("architecture_scene.py", "ArchitectureBreakdownScene"),
    ("benchmark_scene.py", "BenchmarkNewsScene"),
])
def test_legacy_scene_renders_empty_formulas_without_indexing_them(tmp_path, scene_file, scene_class):
    root = Path(__file__).resolve().parents[1]
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps({"title": "Regression", "beats": [], "math_formulas": [], "metadata": {}}))
    result = subprocess.run(
        [sys.executable, "-m", "manim", "-ql", "-s", "-r", "180,320", "--fps", "15",
         "--media_dir", str(tmp_path / "media"), str(root / "manim_engine" / "scenes" / scene_file), scene_class],
        cwd=root, env={**os.environ, "ACTIVE_SPEC_PATH": str(spec)},
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stderr[-4000:]
