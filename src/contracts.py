from dataclasses import dataclass, field
from typing import List, Dict, Any


@dataclass
class Finding:
    finding_id: str
    clause_id: str
    rule_id: str
    label: str
    severity: str
    reason: str
    evidence_quote: str
    remediation: str = ""


@dataclass
class WorkflowState:
    document_text: str

    current_state: str = "INIT"
    step_count: int = 0
    max_steps: int = 20

    trace: List[str] = field(default_factory=list)

    clauses: List[Dict[str, Any]] = field(default_factory=list)
    rules: List[Dict[str, Any]] = field(default_factory=list)
    findings: List[Finding] = field(default_factory=list)
    uncertain_items: List[Dict[str, Any]] = field(default_factory=list)
    compliant_items: List[Dict[str, Any]] = field(default_factory=list)

    review_rounds: int = 0

    final_output: Dict[str, Any] = field(default_factory=dict)