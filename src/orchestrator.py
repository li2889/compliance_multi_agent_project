from src.agents.agents import (
    ClauseExtractionAgent,
    PolicyAgent,
    MatchingAgent,
    RemediationAgent,
)
from src.contracts import WorkflowState


class ComplianceOrchestrator:
    def __init__(self):
        self.extractor = ClauseExtractionAgent()
        self.policy = PolicyAgent()
        self.matcher = MatchingAgent()
        self.remediator = RemediationAgent()

    def log(self, state: WorkflowState, agent_name: str, message: str):
        state.trace.append(f"[{state.current_state}] {agent_name}: {message}")

    def run(self, text):
        state = WorkflowState(document_text=text)

        # Step 1: clause extraction
        state.current_state = "INIT"
        state.clauses = self.extractor.run(state)
        self.log(state, "ClauseExtractionAgent", f"Extracted {len(state.clauses)} clauses")

        # Step 2: load rules
        state.current_state = "POLICY_LOADED"
        state.rules = self.policy.run(state)
        self.log(state, "PolicyAgent", f"Loaded {len(state.rules)} rules")

        # Step 3: matching
        state.current_state = "MATCHED"
        state.findings, state.uncertain_items, state.compliant_items = self.matcher.run(state)
        self.log(
            state,
            "MatchingAgent",
            f"Generated {len(state.findings)} findings, {len(state.uncertain_items)} uncertain items and {len(state.compliant_items)} compliant items"
        )

        # Step 4: remediation
        state.current_state = "REMEDIATED"
        self.remediator.run(state)
        self.log(state, "RemediationAgent", "Added remediation suggestions")

        # Step 5: finalize
        state.current_state = "DONE"
        self.log(state, "System", "Report generated successfully")

        # 默认决策
        final_decision = "APPROVED"

        # 规则1：高风险违规 → 直接拒绝
        for f in state.findings:
            if f.severity == "high":
                final_decision = "REJECTED"
                break

        # 规则2：如果没有被拒绝，但存在不确定项 → 人工审核
        if final_decision != "REJECTED" and len(state.uncertain_items) > 0:
            final_decision = "HUMAN_REVIEW"
        
        self.log(state, "Decision", f"Final decision: {final_decision}")
        
        state.final_output = {
            "findings": [
                {
                    "finding_id": f.finding_id,
                    "rule": f.rule_id,
                    "label": f.label,
                    "severity": f.severity,
                    "reason": f.reason,
                    "evidence_quote": f.evidence_quote,
                    "fix": f.remediation,
                }
                for f in state.findings
            ],
            "uncertain_items": state.uncertain_items,
            "compliant_items": state.compliant_items,
            "final_decision": final_decision,
            "trace": state.trace,
        }

        return state