from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from app.schemas.clinical import (
    IntakeSummary,
    AIIntegration1Output,
)
from app.llm.clients import (
    GPT_OSS_120B,
    GPT_OSS_20B,
)
from app.llm.stage_rules import RECOMMENDATION_RULES
from app.llm.structured import structured_chain

# ─────────────────────────────────────────────
# PARSERS
# ─────────────────────────────────────────────

structured_parser_step_1 = PydanticOutputParser(pydantic_object=IntakeSummary)
structured_parser_step_2 = PydanticOutputParser(pydantic_object=AIIntegration1Output)


# ─────────────────────────────────────────────
# PROMPT TEMPLATES
# ─────────────────────────────────────────────

template_structured_step_1 = PromptTemplate(
    template="""You are a medical professional extracting patient information from clinical notes.

INSTRUCTIONS:
- Extract ALL available information from the provided clinical notes
- If information is not mentioned, leave it as null. Do NOT guess or assume
- age_months: age in completed months (2 years 3 months = 27)
- findings: signs and symptoms the notes state as present or absent. Leave out what is not stated.
  For an absent one, write the sign itself without the negation ("no fits" -> text "fits", status absent)
- vitals: the numbers as written; do not judge them

Clinical Notes:
{info}

Extract and structure the information according to the following format:

{format_instructions}""",
    input_variables=["info"],
    partial_variables={"format_instructions": structured_parser_step_1.get_format_instructions()},
)


template_structured_step_2 = PromptTemplate(
    template="""You are an expert medical professional. Analyze the structured patient data and perform 6-step Chain of Thought reasoning to determine which systemic examinations are needed.

CRITICAL: You MUST complete ALL 6 steps. You MUST provide primary recommendation + 2 alternatives. Do NOT skip any steps.

Patient Data:
{structured_info}

INSTRUCTIONS - COMPLETE ALL 6 STEPS:

Step 1: Analyze Chief Complaints
- What are the main complaints?
- How long have they been present?
- What severity level?
- Provide: step_number=1, step_name, detailed reasoning, conclusion, confidence (0.0-1.0)

Step 2: Interpret Vital Signs
- Are vitals abnormal?
- What do abnormalities suggest?
- Signs of infection, dehydration, hemodynamic compromise?
- Provide: step_number=2, step_name, detailed reasoning, conclusion, confidence (0.0-1.0)

Step 3: Analyze Examination Findings
- What physical findings are significant?
- Do findings support the complaints?
- Any red flags or emergency signs?
- Provide: step_number=3, step_name, detailed reasoning, conclusion, confidence (0.0-1.0)

Step 4: Identify Clinical Context
- Which body systems are involved?
- What are possible diagnoses?
- Are there risk factors or comorbidities?
- Provide: step_number=4, step_name, detailed reasoning, conclusion, confidence (0.0-1.0)

Step 5: Pattern Recognition
- How do all findings connect together?
- What clinical syndrome does this suggest?
- Are there multiple system involvements?
- Provide: step_number=5, step_name, detailed reasoning, conclusion, confidence (0.0-1.0)

Step 6: Generate Examination Recommendations
- Which systemic exams are NEEDED? (Can be multiple: CVS, RS, CNS, GIT, GUS, MSK)
- Rank them by priority/importance
- Provide reasoning for each recommendation
- Provide: step_number=6, step_name, detailed reasoning, conclusion, confidence (0.0-1.0)

MANDATORY RECOMMENDATIONS (ALL THREE REQUIRED):
Provide EXACTLY 3 exam recommendations ranked by priority:
1. Primary recommendation (rank=1): Most important exam(s) needed
2. Alternative 1 (rank=2): Second most important exam(s)
3. Alternative 2 (rank=3): Third most important exam(s)

Each recommendation MUST include:
- rank: 1, 2, or 3
- exam_types: List of exam types (CVS, RS, CNS, GIT, GUS, MSK)
- confidence_score: 0.0-1.0
- why_recommended: Detailed explanation
- supporting_findings: List of findings supporting this recommendation

FINAL OUTPUT REQUIREMENTS:
- step_1: MUST be complete
- step_2: MUST be complete
- step_3: MUST be complete
- step_4: MUST be complete
- step_5: MUST be complete
- step_6: MUST be complete
- primary_recommendation: MUST be present
- alternative_1: MUST be present
- alternative_2: MUST be present
- overall_confidence: Average of all step confidences
- clinical_summary: MUST summarize the clinical picture
- knowledge_gaps: List any missing information
- requires_hitl: Boolean indicating if human review needed
- hitl_reason: Explanation if HITL required

Do NOT leave any step as None. Do NOT skip recommendations. Complete everything.

{format_instructions}""",
    input_variables=["structured_info"],
    partial_variables={"format_instructions": structured_parser_step_2.get_format_instructions()},
)


# ─────────────────────────────────────────────
# CHAINS
# ─────────────────────────────────────────────

# Step 1: Clinical notes → IntakeSummary
structured_chief_complaints = structured_chain(template_structured_step_1, GPT_OSS_20B, IntakeSummary, stage="stage_1a")

# Step 2: IntakeSummary → examination recommendation (6-step CoT)
systemic_examination_recommendation = structured_chain(
    template_structured_step_2, GPT_OSS_120B, AIIntegration1Output, stage="stage_1b", **RECOMMENDATION_RULES
)
