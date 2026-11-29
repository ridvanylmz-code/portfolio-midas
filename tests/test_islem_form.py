"""İşlem Gir formu (docs/islem/index.html): toplu giriş tanımı Python ile aynı mı, gönderdiği iş akışları ve girdiler var mı. Ağ yok."""
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "docs/islem/index.html").read_text(encoding="utf-8")


def js_spec():
    body = re.search(r"var SPEC=\{(.*?)\};", PAGE, re.S).group(1)
    return {k: tuple(re.findall(r'"(\w+)"', v)) for k, v in re.findall(r"(\w+):\[(.*?)\]", body)}


def test_form_spec_matches_python(load):
    assert js_spec() == load().update_position.BATCH_SPEC


def test_form_targets_existing_workflows_and_inputs():
    for wf in re.findall(r'wf:"([\w.-]+\.yml)"', PAGE):
        y = yaml.safe_load((ROOT / ".github/workflows" / wf).read_text(encoding="utf-8"))
        inputs = y[True]["workflow_dispatch"]["inputs"] if True in y else y["on"]["workflow_dispatch"]["inputs"]
        assert {"batch", "confirm", "action"} <= set(inputs), wf
        assert "undo" in inputs["action"]["options"], wf
