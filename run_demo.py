from src.langgraph_workflow import ComplianceLangGraphWorkflow
from src.contracts import WorkflowState
from langgraph.types import Command
import json

THREAD_ID = "compliance-demo-thread"


if __name__ == "__main__":
    text = input("Enter contract text: ")

    workflow = ComplianceLangGraphWorkflow()
    state = workflow.run(text, thread_id=THREAD_ID)

    # 如果图在 human_review 节点中断
    while "__interrupt__" in state.final_output:
        print("\n=== HUMAN REVIEW REQUIRED ===")
        print("This case contains uncertain items and requires human review.")

        action = input("Choose action (yes/no/retry): ").strip().lower()

        if action == "retry":
            edited_text = input("Enter revised contract text: ").strip()
            resume_payload = {
                "action": "retry",
                "edited_text": edited_text,
            }
        else:
            resume_payload = {
                "action": action,
            }

        resumed = workflow.graph.invoke(
            Command(resume=resume_payload),
            config={"configurable": {"thread_id": THREAD_ID}},
        )

        if "__interrupt__" in resumed:
            # retry 后如果再次进入 HUMAN_REVIEW，继续循环
            state = WorkflowState(document_text=text)
            state.final_output = {"__interrupt__": resumed["__interrupt__"]}
        else:
            state = WorkflowState(**resumed)

    print("\n=== TRACE ===")
    for item in state.trace:
        print(item)

    print("\n=== FINAL OUTPUT ===")
    print(json.dumps(state.final_output, indent=2, ensure_ascii=False))