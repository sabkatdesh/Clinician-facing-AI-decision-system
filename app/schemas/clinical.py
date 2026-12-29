from typing import List, Optional, Literal, Union
from pydantic import BaseModel, Field, ConfigDict, field_validator


# ─────────────────────────────────────────────
# PATIENT INFO MODELS
# ─────────────────────────────────────────────


# ─────────────────────────────────────────────
# INTAKE SUMMARY (M06a): what stage 1A extracts. No ids or timestamps (E6).
# ─────────────────────────────────────────────

class IntakeFinding(BaseModel):
    text: str
    status: Literal["present", "absent"] = "present"


class IntakeVitals(BaseModel):
    """Numbers as written. Nothing here judges them (ADR 0004)."""

    temperature_c: Optional[float] = None
    heart_rate: Optional[float] = None
    respiratory_rate: Optional[float] = None
    spo2: Optional[float] = None
    bp_systolic: Optional[float] = None
    bp_diastolic: Optional[float] = None
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None
    muac_cm: Optional[float] = None


class IntakeSummary(BaseModel):
    name: Optional[str] = None
    patient_id: Optional[str] = Field(default=None, description="Hospital number, only if written")
    contact_number: Optional[str] = None
    address: Optional[str] = None
    age_months: Optional[int] = Field(default=None, description="Age in completed months")
    sex: Optional[Literal["M", "F"]] = None
    complaints: List[str] = Field(default_factory=list, description="Each complaint with its duration")
    findings: List[IntakeFinding] = Field(
        default_factory=list, description="Signs and symptoms stated as present or absent. Leave out what is not stated"
    )
    vitals: IntakeVitals = Field(default_factory=IntakeVitals)
    medications: List[str] = Field(default_factory=list)
    drug_allergies: List[str] = Field(default_factory=list)
    history: List[str] = Field(default_factory=list, description="Past, birth, family and immunisation history")

    @field_validator("complaints", "findings", "medications", "drug_allergies", "history", mode="before")
    @classmethod
    def _no_null_lists(cls, value):
        return [] if value is None else value

    @field_validator("sex", mode="before")
    @classmethod
    def _sex_letter(cls, value):
        """"Male" and "F" are read; anything else is unknown."""
        letter = str(value or "").strip()[:1].upper()
        return letter if letter in ("M", "F") else None

    @field_validator("vitals", mode="before")
    @classmethod
    def _no_null_vitals(cls, value):
        return {} if value is None else value


# ─────────────────────────────────────────────
# CHAIN OF THOUGHT & AI INTEGRATION 1 MODELS
# ─────────────────────────────────────────────

class CoTStep(BaseModel):
    """Single step in Chain of Thought reasoning"""
    step_number: Optional[int] = Field(None, description="Step number 1-6")
    step_name: Optional[str] = Field(None, description="Name of this reasoning step")
    reasoning: Optional[str] = Field(None, description="Detailed reasoning at this step")
    conclusion: Optional[Union[str, List[str], dict]] = Field(None, description="Conclusion from this step")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence 0-1")
    model_config = ConfigDict(arbitrary_types_allowed=True)


class ExaminationRecommendation(BaseModel):
    """Single examination recommendation"""
    rank: Optional[int] = Field(None, ge=1, le=3, description="Rank 1-3")
    exam_types: Optional[List[Literal["CVS", "RS", "CNS", "GIT", "GUS", "MSK"]]] = Field(
        None, description="Types of systemic examinations needed"
    )
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence 0-1")
    why_recommended: Optional[str] = Field(None, description="Why these exams are recommended")
    supporting_findings: Optional[List[str]] = Field(None, description="Clinical findings supporting this")


class AIIntegration1Output(BaseModel):
    """
    AI System Integration 1: Stage 1 Problem Identification
    6-Step Chain of Thought with Structured Recommendations
    """
    # 6 CoT Steps
    step_1: Optional[CoTStep] = Field(None, description="Step 1: Analyze Chief Complaints")
    step_2: Optional[CoTStep] = Field(None, description="Step 2: Interpret Vital Signs")
    step_3: Optional[CoTStep] = Field(None, description="Step 3: Analyze Examination Findings")
    step_4: Optional[CoTStep] = Field(None, description="Step 4: Identify Clinical Context")
    step_5: Optional[CoTStep] = Field(None, description="Step 5: Pattern Recognition")
    step_6: Optional[CoTStep] = Field(None, description="Step 6: Generate Recommendations")

    # Recommendations (3 options)
    primary_recommendation: Optional[ExaminationRecommendation] = Field(
        None, description="Primary recommended examination"
    )
    alternative_1: Optional[ExaminationRecommendation] = Field(
        None, description="Alternative recommendation 1"
    )
    alternative_2: Optional[ExaminationRecommendation] = Field(
        None, description="Alternative recommendation 2"
    )

    # Overall Assessment
    overall_confidence: Optional[float] = Field(
        None, ge=0.0, le=1.0, description="Overall confidence in recommendations"
    )
    clinical_summary: Optional[str] = Field(
        None, description="Summary of clinical assessment"
    )
    knowledge_gaps: Optional[List[str]] = Field(
        None, description="Missing information"
    )
    requires_hitl: Optional[bool] = Field(
        None, description="Does this require human review?"
    )
    hitl_reason: Optional[str] = Field(
        None, description="Why HITL is needed (if applicable)"
    )



# ─────────────────────────────────────────────
# AI INTEGRATION 2: SYSTEMIC EXAMINATION COT
# ─────────────────────────────────────────────
