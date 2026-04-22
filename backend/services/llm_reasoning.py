import ollama
import json


MODEL = "llama3.2"


def explain_gap(control_id: str, title: str, section: str, status: str,
                matched_chunk: str, remediation: list) -> dict:
    prompt = f"""You are a compliance auditor specialising in Indian data protection law.

Control: {control_id} — {title} ({section})
Status: {status}
Policy excerpt: "{matched_chunk}"

Task: In 2-3 sentences explain WHY this control is {status.lower().replace('_', ' ')}.
Then give the single most important action to fix it.

Respond in this exact JSON format:
{{
  "explanation": "...",
  "priority_action": "..."
}}"""

    try:
        response = ollama.chat(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.1, "num_predict": 200}
        )
        text = response["message"]["content"].strip()
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            return json.loads(text[start:end])
        return {"explanation": text, "priority_action": remediation[0] if remediation else ""}
    except Exception as e:
        return {"explanation": f"Analysis unavailable: {str(e)}", "priority_action": remediation[0] if remediation else ""}


def explain_summary(organisation: str, summary: dict) -> str:
    prompt = f"""You are a compliance officer writing an executive summary.

Organisation: {organisation}
Framework: DPDP Act 2023
Compliance: {summary['compliance_percentage']}%
Compliant controls: {summary['compliant']}/{summary['total_controls']}
Critical gaps: {', '.join(summary['critical_gaps']) if summary['critical_gaps'] else 'None'}
Max penalty exposure: INR {summary['max_penalty_exposure_inr'] / 1e7:.0f} Crore

Write a 3-sentence executive summary for the CEO. Be direct and specific about the risk."""

    try:
        response = ollama.chat(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.2, "num_predict": 150}
        )
        return response["message"]["content"].strip()
    except Exception as e:
        return f"Executive summary unavailable: {str(e)}"
