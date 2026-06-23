import os
import yaml
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load_settings(path=None):
    if path is None:
        path = os.path.join(BASE_DIR, "config", "settings.yaml")
    with open(path) as f:
        raw = f.read()
    for key, val in os.environ.items():
        raw = raw.replace(f"${{{key}}}", val)
    return yaml.safe_load(raw)

def load_metrics_registry(path=None):
    if path is None:
        path = os.path.join(BASE_DIR, "config", "metrics_registry.yaml")
    with open(path) as f:
        return yaml.safe_load(f)

settings = load_settings()
metrics_registry = load_metrics_registry()
# Metrics where a LOWER score is better (the inverse of most metrics).
# Used everywhere pass/fail or color-coding is decided, so this is the
# single source of truth for "which direction is good" per metric.
LOWER_IS_BETTER_METRICS = {"hallucination", "bias"}

# Sane defaults for every metric implemented in evaluators/*.py, used for
# any metric not explicitly set in config/settings.yaml's thresholds block.
DEFAULT_THRESHOLDS = {
    "faithfulness": 0.65,
    "answer_relevancy": 0.80,
    "context_precision": 0.70,
    "context_recall": 0.70,
    "hallucination": 0.20,
    "bias": 0.10,
    "task_completion": 0.70,
    "tool_correctness": 0.70,
    "bleu": 0.30,
    "rouge_l": 0.50,
}

def get_thresholds(cfg: dict = None) -> dict:
    """Merge config/settings.yaml's `thresholds:` block over DEFAULT_THRESHOLDS,
    so every metric always has a usable threshold even if not explicitly configured."""
    cfg = cfg if cfg is not None else settings
    configured = (cfg or {}).get("thresholds", {}) or {}
    merged = dict(DEFAULT_THRESHOLDS)
    merged.update({k: v for k, v in configured.items() if v is not None})
    return merged

def passes(metric: str, score, thresholds: dict = None) -> bool:
    """Direction-aware pass/fail for a single (metric, score) pair.
    Lower-is-better metrics (hallucination, bias) pass when score <= threshold;
    everything else passes when score >= threshold."""
    if score is None:
        return False
    thresholds = thresholds if thresholds is not None else get_thresholds()
    t = thresholds.get(metric, DEFAULT_THRESHOLDS.get(metric, 0.7))
    if metric in LOWER_IS_BETTER_METRICS:
        return score <= t
    return score >= t