from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

from src.contracts import WorkflowState
from src.agents.agents import (
    ClauseExtractionAgent,
    PolicyAgent,
    MatchingAgent,
    RemediationAgent,
)


class ComplianceLangGraphWorkflow:
    def __init__(self):
        self.extractor = ClauseExtractionAgent()
        self.policy = PolicyAgent()
        self.matcher = MatchingAgent()
        self.remediator = RemediationAgent()

        self.graph = self._build_graph()

    def log(self, state: WorkflowState, agent_name: str, message: str):
        state.trace.append(f"[{state.current_state}] {agent_name}: {message}")

    def extract_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "INIT"
        state.review_rounds += 1
        state.clauses = self.extractor.run(state)
        self.log(
            state,
            "ClauseExtractionAgent",
            f"Extracted {len(state.clauses)} clauses",
        )
        return state

    def policy_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "POLICY_LOADED"
        state.rules = self.policy.run(state)
        self.log(
            state,
            "PolicyAgent",
            f"Loaded {len(state.rules)} rules",
        )
        return state

    def match_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "MATCHED"
        state.findings, state.uncertain_items, state.compliant_items = self.matcher.run(state)
        self.log(
            state,
            "MatchingAgent",
            (
                f"Generated {len(state.findings)} findings, "
                f"{len(state.uncertain_items)} uncertain items and "
                f"{len(state.compliant_items)} compliant items"
            ),
        )
        return state

    def remediate_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "REMEDIATED"
        self.remediator.run(state)
        self.log(
            state,
            "RemediationAgent",
            "Added remediation suggestions",
        )
        return state

    def finalize_node(self, state: WorkflowState) -> WorkflowState:
        state.current_state = "DONE"

        final_decision = "APPROVED"

        for finding in state.findings:
            if finding.severity == "high":
                final_decision = "REJECTED"
                break

        if final_decision != "REJECTED" and len(state.uncertain_items) > 0:
            final_decision = "HUMAN_REVIEW"

        self.log(state, "Decision", f"Final decision: {final_decision}")

        # 保留已有 human_review_history（如果有），否则初始化为空列表
        history = state.final_output.get("human_review_history", [])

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
            "summary": {
                "total_findings": len(state.findings),
                "total_uncertain_items": len(state.uncertain_items),
                "total_compliant_items": len(state.compliant_items),
                "review_rounds": state.review_rounds,
            },
            "human_review_history": history,
            "final_decision": final_decision,
            "trace": state.trace,
        }
        return state

    def human_review_node(self, state: WorkflowState) -> Command:
        state.current_state = "HUMAN_REVIEW"

        decision = interrupt(
            {
                "message": "Human review required for uncertain compliance result",
                "current_decision": state.final_output.get("final_decision"),
                "uncertain_items": state.uncertain_items,
                "findings": [
                    {
                        "rule": f.rule_id,
                        "label": f.label,
                        "severity": f.severity,
                        "reason": f.reason,
                    }
                    for f in state.findings
                ],
                "allowed_actions": ["yes", "no", "retry"],
            }
        )

        if isinstance(decision, dict):
            action = str(decision.get("action", "no")).strip().lower()
            edited_text = decision.get("edited_text")
        else:
            action = str(decision).strip().lower()
            edited_text = None

        history = state.final_output.get("human_review_history", [])

        if action in ("yes", "y"):
            history.append(
                {
                    "action": "yes",
                    "edited_text_provided": False,
                }
            )
            state.final_output["human_review_history"] = history
            state.final_output["final_decision"] = "APPROVED"
            self.log(state, "HumanReview", "Human approved the request")
            state.final_output["trace"] = state.trace
            state.final_output["human_review_result"] = "yes"
            return Command(update=state, goto=END)

        if action == "retry":
            history.append(
                {
                    "action": "retry",
                    "edited_text_provided": bool(edited_text),
                    "edited_text": edited_text if edited_text else "",
                }
            )
            state.final_output["human_review_history"] = history

            if edited_text:
                state.document_text = edited_text
                self.log(state, "HumanReview", "Human edited the text and requested retry")
            else:
                self.log(state, "HumanReview", "Human requested retry without editing")

            state.clauses = []
            state.rules = []
            state.findings = []
            state.uncertain_items = []
            state.compliant_items = []

            return Command(update=state, goto="extract")

        history.append(
            {
                "action": "no",
                "edited_text_provided": False,
            }
        )
        state.final_output["human_review_history"] = history
        state.final_output["final_decision"] = "REJECTED"
        self.log(state, "HumanReview", "Human rejected the request")
        state.final_output["trace"] = state.trace
        state.final_output["human_review_result"] = "no"
        return Command(update=state, goto=END)

    def after_finalize(self, state: WorkflowState) -> str:
        final_decision = state.final_output.get("final_decision")

        if final_decision == "HUMAN_REVIEW":
            return "human_review"

        return "end"

    def _build_graph(self):
        builder = StateGraph(WorkflowState)

        builder.add_node("extract", self.extract_node)
        builder.add_node("policy", self.policy_node)
        builder.add_node("match", self.match_node)
        builder.add_node("remediate", self.remediate_node)
        builder.add_node("finalize", self.finalize_node)
        builder.add_node("human_review", self.human_review_node)

        builder.add_edge(START, "extract")
        builder.add_edge("extract", "policy")
        builder.add_edge("policy", "match")
        builder.add_edge("match", "remediate")
        builder.add_edge("remediate", "finalize")

        builder.add_conditional_edges(
            "finalize",
            self.after_finalize,
            {
                "human_review": "human_review",
                "end": END,
            },
        )

        checkpointer = MemorySaver()
        return builder.compile(checkpointer=checkpointer)

    def run(self, text: str, thread_id: str = "compliance-demo-thread") -> WorkflowState:
        initial_state = WorkflowState(document_text=text)

        result = self.graph.invoke(
            initial_state,
            config={"configurable": {"thread_id": thread_id}},
        )

        if "__interrupt__" in result:
            state = WorkflowState(document_text=text)
            state.final_output = {"__interrupt__": result["__interrupt__"]}
            return state

        return WorkflowState(**result)