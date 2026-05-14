from src.contracts import Clause, Finding
from src.utils.tools import load_rules
from pathlib import Path
import yaml


class ClauseExtractionAgent:
    def run(self, state):
        text = state.document_text.lower()
        clauses = []

        if (
            "retain data" in text
            or "delete retained data" in text
            or "retention period" in text
        ):
            clauses.append(
                {
                    "clause_id": "c1",
                    "topic": "data_retention",
                    "text": text,
                    "section": "1",
                }
            )

        if (
            "not liable" in text
            or "no liability" in text
            or "limited liability" in text
            or "liability shall be" in text
        ):
            clauses.append(
                {
                    "clause_id": "c2",
                    "topic": "liability",
                    "text": text,
                    "section": "2",
                }
            )

        if (
            "privacy notice" in text
            or "personal data" in text
            or "personal information" in text
        ):
            clauses.append(
                {
                    "clause_id": "c3",
                    "topic": "privacy_notice",
                    "text": text,
                    "section": "3",
                }
            )

        if (
            "privacy notice" not in text
            and "personal data" not in text
            and "personal information" not in text
        ):
            clauses.append(
                {
                    "clause_id": "c3",
                    "topic": "privacy_notice",
                    "text": "missing privacy notice",
                    "section": "3",
                }
            )

        return clauses


import yaml


class PolicyAgent:
    def __init__(self, rules_path: str = "src/config/policy_rules.yaml"):
        self.rules_path = rules_path

    def run(self, state):
        rules = self._load_rules()

        normalized_rules = []
        for r in rules:
            normalized_rules.append(
                {
                    "rule_id": r.get("rule_id"),
                    "topic": r.get("topic"),
                    "description": r.get("description", ""),
                    "patterns": r.get("patterns", {}),
                    "severity": r.get("severity", "medium"),
                    "reason_templates": r.get("reason_templates", {}),
                    "remediation_templates": r.get("remediation_templates", {}),
                }
            )

        return normalized_rules

    def _load_rules(self):
        path = Path(self.rules_path)

        with path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        return data.get("rules", [])


class MatchingAgent:
    def run(self, state):
        findings = []
        uncertain_items = []
        compliant_items = []
        idx = 1

        for c in state.clauses:
            text = c["text"].lower()

            for r in state.rules:
                if c["topic"] != r["topic"]:
                    continue

                patterns = r.get("patterns", {})

                violation_patterns = patterns.get("violation", [])
                compliant_patterns = patterns.get("compliant", [])
                uncertain_patterns = patterns.get("uncertain", [])
                reason_templates = r.get("reason_templates", {})
                remediation_templates = r.get("remediation_templates", {})

                outcome = "COMPLIANT"
                reason = ""

                # ===== 1. 判断 violation =====
                if any(p in text for p in violation_patterns):
                    outcome = "VIOLATION"
                    reason = reason_templates.get("violation", "Violation detected.")

                # ===== 2. 判断 compliant =====
                elif any(p in text for p in compliant_patterns):
                    outcome = "COMPLIANT"
                    reason = reason_templates.get("compliant", "Clause is compliant.")

                # ===== 3. 判断 uncertain =====
                elif any(p in text for p in uncertain_patterns):
                    outcome = "UNCERTAIN"
                    reason = reason_templates.get("uncertain", "Clause requires further review.")

                else:
                    outcome = "UNCERTAIN"
                    reason = reason_templates.get("uncertain", "Clause requires further review.")

                # ===== 4. 写入结果 =====
                if outcome == "VIOLATION":
                    findings.append(
                        Finding(
                            finding_id=f"f{idx}",
                            clause_id=c["clause_id"],
                            rule_id=r["rule_id"],
                            label=c["topic"],
                            severity=r["severity"],
                            reason=reason,
                            evidence_quote=c["text"],
                            remediation=remediation_templates.get("violation", ""),
                        )
                    )
                    idx += 1

                elif outcome == "COMPLIANT":
                    compliant_items.append(
                        {
                            "clause_id": c["clause_id"],
                            "rule_id": r["rule_id"],
                            "label": c["topic"],
                            "reason": reason,
                            "evidence_quote": c["text"],
                            "remediation": remediation_templates.get("compliant", ""),
                        }
                    )

                elif outcome == "UNCERTAIN":
                    uncertain_items.append(
                        {
                            "clause_id": c["clause_id"],
                            "rule_id": r["rule_id"],
                            "label": c["topic"],
                            "reason": reason,
                            "evidence_quote": c["text"],
                            "remediation": remediation_templates.get("uncertain", ""),
                        }
                    )

        return findings, uncertain_items, compliant_items


class RemediationAgent:
    def run(self, state):
        for f in state.findings:
            if f.label == "data_retention":
                f.remediation = "Add an explicit retention period, such as deleting data within 30 days after contract termination."
            elif f.label == "liability":
                f.remediation = "Replace the broad liability disclaimer with scoped and policy-compliant liability language."
            elif f.label == "privacy_notice":
                f.remediation = "Add an explicit privacy notice clause describing personal data handling obligations."
            else:
                f.remediation = "Review and revise this clause to align with compliance requirements."