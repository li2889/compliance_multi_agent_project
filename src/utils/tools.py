import yaml
from pathlib import Path
from src.contracts import PolicyRule


def load_rules():
    path = Path(__file__).parent.parent / "config" / "policy_rules.yaml"

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    rules = []
    for r in data["rules"]:
        rules.append(
            PolicyRule(
                rule_id=r["rule_id"],
                topic=r["topic"],
                text=r["text"],
                severity_hint=r["severity_hint"],
            )
        )

    return rules