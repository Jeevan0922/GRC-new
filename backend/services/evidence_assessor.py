import ollama
import json
import re


MODEL = "llama3.2"


def assess_evidence(
    evidence_text: str,
    control_id: str,
    control_title: str,
    control_description: str,
    framework: str
) -> dict:
    prompt = f"""You are a senior compliance auditor evaluating evidence for a compliance control.

FRAMEWORK: {framework}
CONTROL: {control_id} — {control_title}
CONTROL REQUIREMENT: {control_description}

EVIDENCE DOCUMENT:
{evidence_text[:2000]}

TASK: Evaluate whether this evidence satisfies the control requirement.

Respond in this exact JSON format:
{{
  "verdict": "SUFFICIENT" | "PARTIAL" | "INSUFFICIENT",
  "confidence": 0.0-1.0,
  "evidence_type": "Policy" | "Procedure" | "Log" | "Report" | "Configuration" | "Screenshot" | "Certificate" | "Other",
  "what_missing": "specific gaps if not sufficient, empty string if sufficient",
  "reasoning": "2-3 sentences explaining your verdict",
  "recommendations": "specific actions to improve evidence if not sufficient, empty string if sufficient"
}}"""

    try:
        response = ollama.chat(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.1, "num_predict": 400}
        )
        text = response["message"]["content"].strip()
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            result = json.loads(text[start:end])
            # Validate verdict
            if result.get("verdict") not in ("SUFFICIENT", "PARTIAL", "INSUFFICIENT"):
                result["verdict"] = "INSUFFICIENT"
            result["confidence"] = float(result.get("confidence", 0.5))
            return result
    except Exception as e:
        pass

    return {
        "verdict": "INSUFFICIENT",
        "confidence": 0.0,
        "evidence_type": "Other",
        "what_missing": "Could not assess evidence automatically.",
        "reasoning": "AI assessment unavailable.",
        "recommendations": "Please review manually."
    }
