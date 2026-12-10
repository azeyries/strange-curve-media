from pipeline.config import SCRIPTS, load_json
from pipeline.validate import validate


def test_all_scripts_valid():
    for p in SCRIPTS.glob("SC-*.json"):
        assert validate(load_json(p)) == [], p.name
