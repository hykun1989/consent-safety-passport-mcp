from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

app = FastAPI(
    title="Consent Safety Passport MCP Server",
    version="0.1.0",
    description="Lightweight MCP-style server for generating surgical consent safety passports.",
)

SERVER_NAME = "consent-safety-passport-mcp"
SERVER_VERSION = "0.1.0"

DEFAULT_TKR_REQUIRED_GAPS = [
    {
        "gap": "Missing laterality",
        "severity": "Critical",
        "patient_safety_impact": "Creates side-specific ambiguity for a right/left knee procedure.",
        "required_action": "Confirm right or left knee and align consent, schedule, surgical plan, and pre-op verification.",
    },
    {
        "gap": "DVT / pulmonary embolism not disclosed",
        "severity": "High",
        "patient_safety_impact": "Omits potentially life-threatening thromboembolic complications.",
        "required_action": "Add DVT and pulmonary embolism disclosure in patient-friendly language.",
    },
    {
        "gap": "Implant failure / revision surgery not disclosed",
        "severity": "High",
        "patient_safety_impact": "Omits long-term implant-related risks and possibility of additional surgery.",
        "required_action": "Add implant loosening, wear, failure, and revision surgery language.",
    },
    {
        "gap": "Nerve / blood vessel injury not disclosed",
        "severity": "High",
        "patient_safety_impact": "Omits important surgical injury risks that may affect function, pain, or circulation.",
        "required_action": "Add nerve and vascular injury disclosure.",
    },
    {
        "gap": "Recovery and rehabilitation expectations missing",
        "severity": "Moderate",
        "patient_safety_impact": "Patient may underestimate pain control, physical therapy, mobility limits, and recovery timeline.",
        "required_action": "Add recovery timeline, rehabilitation, physical therapy, and functional outcome expectations.",
    },
    {
        "gap": "Alternatives and risks of no surgery missing",
        "severity": "Moderate",
        "patient_safety_impact": "Weakens informed choice by not comparing surgery with reasonable non-surgical options.",
        "required_action": "Add alternatives and risks of delaying or declining surgery.",
    },
]


def score_tkr_consent(laterality: str, consent_text: str) -> int:
    text = (consent_text or "").lower()
    score = 100
    if not laterality or laterality.lower() in {"missing", "not specified", "unknown", "none", "n/a"}:
        score -= 20
    required_terms = [
        ("dvt", 8),
        ("pulmonary embol", 10),
        ("blood clot", 6),
        ("nerve", 7),
        ("blood vessel", 7),
        ("implant", 8),
        ("revision", 8),
        ("rehab", 6),
        ("physical therap", 6),
        ("alternative", 8),
        ("not having surgery", 7),
    ]
    for term, penalty in required_terms:
        if term not in text:
            score -= penalty
    for term in ["infection", "bleeding", "anesthesia"]:
        if term not in text:
            score -= 5
    return max(0, min(100, score))


def overall_assessment(score: int) -> str:
    if score >= 80:
        return "Adequate"
    if score >= 60:
        return "Borderline"
    if score >= 20:
        return "Inadequate"
    return "Insufficient information"


def make_revised_tkr_text(laterality: str) -> str:
    side = "[right/left]" if not laterality or laterality.lower() in {"missing", "not specified", "unknown", "none", "n/a"} else laterality
    return (
        f'I consent to total knee replacement surgery on my {side} knee. '
        "I understand that this operation involves removing damaged knee joint surfaces and implanting artificial components. "
        "The expected benefits may include pain relief and improved function, but results cannot be guaranteed. "
        "I understand the risks include, but are not limited to, bleeding; infection, including severe or prosthetic joint infection that may require antibiotics or additional surgery; "
        "blood clots in the leg (deep vein thrombosis); pulmonary embolism; anesthesia complications; wound healing problems; nerve injury; blood vessel injury; fracture; "
        "persistent pain; stiffness; reduced range of motion; implant loosening, wear, breakage, malalignment, instability, or failure; and possible need for additional procedures or revision surgery. "
        "I understand recovery may require pain management, walking assistance, physical therapy, and rehabilitation over weeks to months. "
        "Alternatives may include medications, injections, physical therapy, bracing or assistive devices, activity modification, or choosing not to have surgery. "
        "The risks of not having surgery may include ongoing or worsening pain, reduced mobility, reduced function, and reduced quality of life. "
        "I have had the opportunity to ask questions, and my questions have been answered in a way I understand."
    )


def generate_passport(args: Dict[str, Any]) -> Dict[str, Any]:
    procedure = args.get("procedure") or "total knee replacement"
    laterality = args.get("laterality") or "missing"
    consent_text = args.get("consent_text") or ""
    patient_context = args.get("patient_context") or "Synthetic/de-identified patient context"
    fhir_context = args.get("fhir_context") or {
        "source": "Prompt Opinion synthetic patient record",
        "resource": "Observation",
        "field": "Observation.valueString",
        "access_mode": "read-only",
        "patient_record_updates": "none",
    }

    score = score_tkr_consent(laterality, consent_text)
    assessment = overall_assessment(score)
    passport_id = args.get("passport_id") or f"CSP-{uuid.uuid4().hex[:8].upper()}"
    created_at = datetime.now(timezone.utc).isoformat()
    gap_matrix = args.get("gap_matrix") or DEFAULT_TKR_REQUIRED_GAPS
    wrong_site_alert = {
        "status": "Critical" if str(laterality).lower() in {"missing", "not specified", "unknown", "none", "n/a"} else "No critical laterality gap detected",
        "finding": "Laterality is missing for a side-specific total knee replacement procedure." if str(laterality).lower() in {"missing", "not specified", "unknown", "none", "n/a"} else f"Laterality provided: {laterality}",
        "why_it_matters": "Missing laterality may create ambiguity in consent verification, surgical planning, and perioperative handoff.",
        "required_action": "Confirm right/left knee and align consent, schedule, surgical plan, and pre-op verification workflow.",
    }
    preop_checklist = [
        "Confirm surgical laterality: right or left knee.",
        "Add DVT and pulmonary embolism risk disclosure.",
        "Add severe infection and prosthetic joint infection consequences.",
        "Add nerve and blood vessel injury disclosure.",
        "Add implant loosening, wear, failure, and revision surgery risks.",
        "Add recovery timeline and physical therapy / rehabilitation expectations.",
        "Add alternatives to surgery and risks of not undergoing surgery.",
        "Use teach-back questions to confirm patient understanding before final consent.",
        "Route revised consent wording to surgeon, perioperative nurse, compliance reviewer, legal reviewer, quality team, and risk team.",
    ]
    handoff_note = (
        "Synthetic/de-identified consent safety review identifies an incomplete total knee replacement consent. "
        "Critical issue: missing laterality for a side-specific procedure. High-priority missing disclosures include DVT, pulmonary embolism, severe infection consequences, nerve injury, vascular injury, implant-related complications, revision surgery, recovery/rehabilitation expectations, alternatives, and risks of not undergoing surgery. "
        "Recommend revising consent text, confirming side-specific documentation, and performing patient teach-back before final clinician/legal/compliance review."
    )
    revised_text = args.get("revised_consent_text") or make_revised_tkr_text(laterality)

    markdown = f"""# Consent Safety Passport

## 1. Patient & FHIR Context
- Passport ID: {passport_id}
- Created at: {created_at}
- Patient context: {patient_context}
- FHIR source: {fhir_context.get('source', 'Prompt Opinion synthetic patient record')}
- FHIR resource: {fhir_context.get('resource', 'Observation')}
- FHIR field: {fhir_context.get('field', 'Observation.valueString')}
- Access mode: {fhir_context.get('access_mode', 'read-only')}
- Patient record updates: {fhir_context.get('patient_record_updates', 'none')}

## 2. Safety Verdict
- Consent safety status: Requires clinician/legal/compliance review
- Consent adequacy score: {score} / 100
- Overall assessment: {assessment}

## 3. Wrong-Site / Laterality Sentinel
- Status: {wrong_site_alert['status']}
- Finding: {wrong_site_alert['finding']}
- Why it matters: {wrong_site_alert['why_it_matters']}
- Required action: {wrong_site_alert['required_action']}

## 4. Consent Gap Severity Matrix
| Gap | Severity | Patient Safety Impact | Required Action |
|---|---|---|---|
"""
    for row in gap_matrix:
        markdown += f"| {row['gap']} | {row['severity']} | {row['patient_safety_impact']} | {row['required_action']} |\n"
    markdown += f"""
## 5. Recommended Revised Consent Text
{revised_text}

## 6. Pre-op Action Checklist
"""
    for item in preop_checklist:
        markdown += f"- [ ] {item}\n"
    markdown += f"""
## 7. Compliance Handoff Note
{handoff_note}

## 8. Safety Boundary
This is synthetic/de-identified demo output for review support only. It does not replace surgeon, clinician, legal, compliance, or ethics review.
"""
    return {
        "passport_id": passport_id,
        "created_at": created_at,
        "fhir_context": fhir_context,
        "patient_context": patient_context,
        "procedure": procedure,
        "laterality": laterality,
        "consent_adequacy_score": score,
        "overall_assessment": assessment,
        "wrong_site_laterality_sentinel": wrong_site_alert,
        "gap_matrix": gap_matrix,
        "recommended_revised_consent_text": revised_text,
        "preop_action_checklist": preop_checklist,
        "compliance_handoff_note": handoff_note,
        "safety_boundary": "Synthetic/de-identified demo output for review support only; not a substitute for surgeon, clinician, legal, compliance, or ethics review.",
        "markdown": markdown,
    }

TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "patient_context": {"type": "string", "description": "Synthetic/de-identified patient context summary."},
        "procedure": {"type": "string", "description": "Planned procedure, e.g. total knee replacement."},
        "laterality": {"type": "string", "description": "Laterality/site, or missing/not specified."},
        "consent_text": {"type": "string", "description": "Consent text under review."},
        "intake_risk_findings": {"type": "string", "description": "Findings from Clinical Intake & Risk Agent."},
        "patient_understanding_findings": {"type": "string", "description": "Findings from Patient Understanding Agent."},
        "compliance_findings": {"type": "string", "description": "Findings from Compliance & Final Synthesis Agent."},
        "fhir_context": {"type": "object", "description": "FHIR evidence trace, usually Observation.valueString from Prompt Opinion synthetic patient record.", "additionalProperties": True},
        "passport_id": {"type": "string", "description": "Optional deterministic passport id."},
        "gap_matrix": {"type": "array", "items": {"type": "object"}, "description": "Optional custom gap matrix."},
        "revised_consent_text": {"type": "string", "description": "Optional pre-generated revised consent text."}
    },
    "required": ["procedure", "consent_text"],
    "additionalProperties": True,
}

TOOLS = [
    {
        "name": "generate_consent_safety_passport",
        "description": "Generates an audit-ready Consent Safety Passport from synthetic FHIR Observation context and linked-agent findings. It returns a numeric consent adequacy score, wrong-site/laterality sentinel, gap severity matrix, revised consent wording, pre-op checklist, compliance handoff note, and safety boundary. It is read-only and does not update patient records.",
        "inputSchema": TOOL_SCHEMA,
    }
]


def jsonrpc_result(req_id: Any, result: Any) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def jsonrpc_error(req_id: Any, code: int, message: str, data: Any = None) -> Dict[str, Any]:
    err = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": err}


@app.get("/")
def root():
    return {"name": SERVER_NAME, "version": SERVER_VERSION, "status": "ok", "mcp_endpoint": "/mcp", "tools": [tool["name"] for tool in TOOLS]}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/mcp")
async def mcp_endpoint(request: Request):
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(jsonrpc_error(None, -32700, "Invalid JSON"), status_code=400)
    if isinstance(body, list):
        responses = [handle_jsonrpc_message(item) for item in body]
        responses = [r for r in responses if r is not None]
        if not responses:
            return Response(status_code=204)
        return JSONResponse(responses)
    response = handle_jsonrpc_message(body)
    if response is None:
        return Response(status_code=204)
    return JSONResponse(response)


def handle_jsonrpc_message(msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    req_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}
    if method in {"notifications/initialized", "notifications/cancelled"} and req_id is None:
        return None
    if method == "initialize":
        return jsonrpc_result(req_id, {"protocolVersion": params.get("protocolVersion", "2024-11-05"), "capabilities": {"tools": {"listChanged": False}}, "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION}})
    if method == "ping":
        return jsonrpc_result(req_id, {})
    if method == "tools/list":
        return jsonrpc_result(req_id, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if name != "generate_consent_safety_passport":
            return jsonrpc_error(req_id, -32602, f"Unknown tool: {name}")
        try:
            passport = generate_passport(arguments)
            return jsonrpc_result(req_id, {"content": [{"type": "text", "text": json.dumps(passport, ensure_ascii=False, indent=2)}], "structuredContent": passport, "isError": False})
        except Exception as e:
            return jsonrpc_result(req_id, {"content": [{"type": "text", "text": f"Tool error: {str(e)}"}], "isError": True})
    return jsonrpc_error(req_id, -32601, f"Method not found: {method}")
