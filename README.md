# Compliance Multi-Agent System (LangGraph Version)

A rule-driven compliance review system with human-in-the-loop and iterative refinement, built using LangGraph.

---

## 📌 Project Overview

This project implements a multi-agent compliance review system designed to analyze contract-like text and determine whether it meets predefined policy requirements.

The system simulates a real-world enterprise compliance workflow:

- Extract clauses from input text  
- Match clauses against policy rules  
- Classify results into Violation / Compliant / Uncertain  
- Route uncertain cases to human review  
- Allow human to approve, reject, or revise and retry  
- Produce a structured compliance report  

---

## ⚙️ System Architecture

Workflow:

START → Extract → Policy → Match → Remediate → Finalize  
                          ↓  
                       Human Review (if uncertain)  
                        ├── yes → END  
                        ├── no → END  
                        └── retry → Extract  

---

## 🧠 Key Features

### 1. Rule-driven compliance engine

- Policies are defined in YAML configuration  
- Each rule includes:
  - topic  
  - severity  
  - pattern matching (violation / compliant / uncertain)  
  - reason templates  
  - remediation templates  

---

### 2. Three-state classification

Each clause is classified into:

- VIOLATION  
- COMPLIANT  
- UNCERTAIN  

---

### 3. Structured output

Example structure:

{
  "findings": [...],
  "uncertain_items": [...],
  "compliant_items": [...],
  "summary": {...},
  "human_review_history": [...],
  "final_decision": "...",
  "trace": [...]
}

---

### 4. Human-in-the-loop (HITL)

For uncertain cases, the system pauses and asks for human input:

yes → approve  
no → reject  
retry → revise text and re-run  

---

### 5. Edit-and-retry loop (Core Highlight 🚀)

Unlike simple approval systems, this project supports:

Human revision + automatic re-evaluation

Flow:

UNCERTAIN → Human review → Edit text → Retry → Re-evaluate  

---

### 6. Multi-round review tracking

The system tracks:

- total findings  
- total uncertain items  
- total compliant items  
- number of review rounds  

Example:

"summary": {
  "total_findings": 0,
  "total_uncertain_items": 0,
  "total_compliant_items": 1,
  "review_rounds": 2
}

---

## 🧪 Example Usage

Input:

supplier handles personal information under internal standards  

System result:

UNCERTAIN → requires human review  

Human action:

retry  

Revised input:

supplier includes privacy notice for personal data  

Final result:

APPROVED  

---

## 🧰 Tech Stack

- Python  
- LangGraph (workflow orchestration)  
- YAML (policy configuration)  
- Dataclasses (state management)  

---

## 📁 Project Structure

compliance_multi_agent_project/  
├── src/  
│   ├── agents/  
│   │   └── agents.py  
│   ├── config/  
│   │   └── policy_rules.yaml  
│   ├── contracts.py  
│   ├── langgraph_workflow.py  
├── run_demo.py  
├── README.md  

---

## 🚀 How to Run

Create virtual environment:

python -m venv .venv  

Activate:

.venv\Scripts\activate  

Install dependencies:

pip install langgraph pyyaml  

Run:

python run_demo.py  

---

## 🎯 Project Highlights (For Interviews)

- Rule-driven compliance engine with YAML configuration  
- LangGraph workflow orchestration  
- Three-state classification system  
- Human-in-the-loop decision making  
- Edit-and-retry iterative refinement loop  
- Structured audit-style outputs  
- Review summary and history tracking  

---

## 🔮 Future Improvements

- Clause-level editing instead of full-text replacement  
- LLM-based clause extraction and reasoning  
- Policy auto-generation  
- UI for human review  
- Risk scoring model  

---

## 📌 Summary

This project is a workflow-driven compliance system prototype that combines:

- rule engine  
- structured reasoning  
- human decision-making  
- iterative refinement  

making it close to real enterprise compliance systems.