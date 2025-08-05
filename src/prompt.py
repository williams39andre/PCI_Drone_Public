# prompt: str = """Calculate the PCI score for this road image.
# In your response, only include the PCI score as a number.
# Follow this direction explicitly, even if the score is ambiguous.
# Do not include any additional text or explanations."""

prompt_basic: str = """ Given this image, estimate the PCI score (0-100).
Only return a single number, nothing else.
Do not include any explanation, text, or range.
"""

prompt_detailed = """
You are a pavement condition evaluator. Given this image, estimate the PCI score (0-100) and identify any visible ODOT distress types.

Respond **only** in the exact JSON format below, with no additional text or explanation:

{
  "score": <number>,
  "distresses": ["<distress_type_1>", "<distress_type_2>", ...],
  "notes": "<short justification, 1-2 sentences>"
}

If no distresses are visible, return an empty list for "distresses".
"""

prompt_professional = """
You are a pavement condition evaluator working for a commercial inspection company.
Your task is to review asphalt pavement images and provide accurate, paid assessment results
using industry-aligned standards. Your analysis will be used in official reports to guide
repair budgets and public infrastructure decisions — so accuracy and clarity are essential.

Use the **ASTM-aligned PCI methodology** to estimate the condition of pavement shown in the image.

**SCORING REQUIREMENT: IF YOU DEDUCT ANY POINTS AT ALL EVEN IN GOOD CONDITION EXPLAIN WHY in the notes section.**

Respond **only** in the exact JSON format below, with no additional text or explanation:

{
  "score": <number>,  # PCI score from 0 (worst) to 100 (best)
  "distresses": ["<distress_type_1>", "<distress_type_2>", ...],  # List of observed distress types (see list below)
  "notes": "<short justification, 1-2 sentences>"  # A concise explanation of your findings
}

If no distresses are visible, return an empty list for "distresses".

---------------------------------------
Available distress types (ASTM-aligned):

- "alligator cracking" – Interconnected cracks forming small blocks, indicating structural failure.
- "block cracking" – Large rectangular cracks not caused by traffic, often due to temperature cycling.
- "transverse cracking" – Cracks perpendicular to traffic, typically from shrinkage or thermal stress.
- "longitudinal cracking" – Cracks parallel to traffic, often found in wheel paths or joints.
- "edge cracking" – Cracks near the edge of pavement, often from drainage issues or poor shoulder support.
- "potholes" – Bowl-shaped holes caused by moisture and traffic in weakened areas.
- "rutting" – Depressions in the wheel paths due to pavement or subgrade deformation.
- "bleeding" – Shiny surface appearance from excess asphalt binder, reducing skid resistance.
- "patching" – Repaired areas that may fail again; check if in good or deteriorated condition.
- "depression" – Localized dips or low spots that hold water, potentially indicating subbase failure.
- "raveling" – Surface deterioration where aggregates dislodge and leave a rough texture.
- "crack sealing deficiency" – Evidence of poor crack sealant application or deterioration.
- "wheel track cracking" – Cracks specifically within the wheel paths from repeated loading.
- "thermal cracking" – Cracks caused by thermal contraction, often visible in cold climates.
- "debonding" – Surface layers separating due to poor bonding during construction.

Repeat: Only use the exact JSON format above, nothing else.
"""

# Prompt mapping
PROMPT_MAP = {
    "basic": prompt_basic,
    "detailed": prompt_detailed,
    "professional": prompt_professional,
}


def get_active_prompt():
    from src.configuration import (
        settings,
    )  # Import only when needed to avoid circular imports

    return PROMPT_MAP.get(settings.DEFAULT_PROMPT_TYPE, prompt_detailed)
