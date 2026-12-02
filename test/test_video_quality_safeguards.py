from types import SimpleNamespace

import pytest

from pipeline.auto_produce import auto_produce, enforce_script_quality_for_publication, enforce_visual_quality_for_publication, reject_known_fabricated_defaults
from pipeline.llm_router import enforce_script_schema
from pipeline.visual_director import VisualDirector
from pipeline.benchmark_extractor import BenchmarkExtractor


def test_missing_evidence_does_not_create_hardware_claims():
    result = enforce_script_schema({"beats": [], "math_formulas": []}, "Code review")
    assert result["math_formulas"] == []
    assert not result.get("benchmark_comparison")
    assert not result.get("code_snippet")
    assert "payoff_stat" not in result["metadata"]
    assert "scale_metric" not in result["metadata"]


def test_supplied_formula_keeps_its_beat_without_filling_others():
    result = enforce_script_schema({"math_formulas": [{"beat_id": 3, "latex": "$x+y$"}]}, "Example")
    assert len(result["math_formulas"]) == 1
    assert result["math_formulas"][0]["beat_id"] == 3
    assert result["math_formulas"][0]["latex"] == "$x+y$"


def test_rejected_script_blocks_publication_but_allows_local_review():
    report = SimpleNamespace(passed=False, summary_verdict="below threshold")
    enforce_script_quality_for_publication(report, publishing=False)
    with pytest.raises(RuntimeError, match="below threshold"):
        enforce_script_quality_for_publication(report, publishing=True)
    enforce_script_quality_for_publication(SimpleNamespace(passed=True), publishing=True)


def test_cached_fabricated_benchmark_is_blocked_for_publication():
    spec = {"benchmark_comparison": {"contestants": [{"value": 1180}, {"value": 450.0}], "delta_badge": "+2.6x SPEEDUP"}}
    reject_known_fabricated_defaults(spec, publishing=False)
    with pytest.raises(RuntimeError, match="fabricated benchmark"):
        reject_known_fabricated_defaults(spec, publishing=True)


def test_cached_fabricated_formula_is_blocked_for_publication():
    spec = {"math_formulas": [{"latex": r"$\mathrm{Throughput}_{\mathrm{SOTA}} \geq 2.5\times$"}]}
    with pytest.raises(RuntimeError, match="fabricated throughput"):
        reject_known_fabricated_defaults(spec, publishing=True)


def test_visual_director_does_not_synthesize_missing_benchmark(monkeypatch):
    def unexpected(*args, **kwargs):
        raise AssertionError("benchmark fallback must not be called without data")
    monkeypatch.setattr(BenchmarkExtractor, "extract_or_fallback", unexpected)
    spec = {"id": "review", "title": "Code review", "beats": [
        {"beat_id": 5, "text": "The reviewers combine findings.", "visual_focus": "Reviewers converge"}
    ]}
    result = VisualDirector().prepare_storyboard_for_spec(spec, allow_figure_extraction=False)
    assert result["beats"][0]["visual_blueprint"]["layout"] != "horizontal_race_bars"


def test_visual_director_replaces_unbacked_race_blueprint():
    spec = {"id": "review", "title": "Code review", "beats": [{
        "beat_id": 1, "text": "Reviewers inspect the code.",
        "visual_blueprint": {"layout": "horizontal_race_bars", "title": "Benchmark"},
    }]}
    result = VisualDirector().prepare_storyboard_for_spec(spec, allow_figure_extraction=False)
    assert result["beats"][0]["visual_blueprint"]["layout"] == "tree_hierarchy"


@pytest.mark.parametrize("destination", ["publish", "publish_instagram", "publish_x", "publish_linkedin"])
def test_legacy_renderer_cannot_publish_unaudited_defaults(destination):
    with pytest.raises(RuntimeError, match="Legacy scenes"):
        auto_produce(topic="Example", legacy_engine=True, **{destination: True})


def test_unavailable_vision_cannot_pass_a_required_publication_gate():
    # A contradictory "pass" must not hide the fact that no model inspected it.
    report = {"provider_unavailable": True, "passed_quality_gate": True}
    with pytest.raises(RuntimeError, match="held for review"):
        enforce_visual_quality_for_publication(report, required=True, allow_provider_outage=False)
    enforce_visual_quality_for_publication(report, required=False, allow_provider_outage=False)


def test_visual_quality_gate_requires_a_real_pass():
    with pytest.raises(RuntimeError, match="did not pass"):
        enforce_visual_quality_for_publication({"passed_quality_gate": False}, required=True, allow_provider_outage=False)
    enforce_visual_quality_for_publication({"passed_quality_gate": True, "provider_unavailable": False}, required=True, allow_provider_outage=False)
