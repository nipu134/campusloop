"""Contract test: every Flask API route must be documented in openapi.yaml and vice versa."""
import os
import re

import yaml

from app import BASE_DIR, create_app


def _flask_routes(app):
    routes = set()
    for rule in app.url_map.iter_rules():
        if not (rule.rule.startswith("/api") or rule.rule == "/health"):
            continue
        path = re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", rule.rule)
        for method in rule.methods - {"HEAD", "OPTIONS"}:
            routes.add((method.lower(), path))
    return routes


def test_openapi_matches_flask_routes(tmp_path):
    with open(os.path.join(BASE_DIR, "openapi.yaml"), encoding="utf-8") as fh:
        spec = yaml.safe_load(fh)
    documented = {(m, p) for p, ops in spec["paths"].items() for m in ops}
    assert documented == _flask_routes(create_app(str(tmp_path / "c.db")))


def test_openapi_basic_structure():
    with open(os.path.join(BASE_DIR, "openapi.yaml"), encoding="utf-8") as fh:
        spec = yaml.safe_load(fh)
    assert spec["openapi"].startswith("3.")
    assert {"User", "Equipment", "Loan", "Notification", "Summary"} <= set(spec["components"]["schemas"])
