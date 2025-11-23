class GeminiPrompts:
    """Prompt templates for Gemini 3 reasoning"""
    
    @staticmethod
    def initial_analysis_prompt(memory_state: dict) -> str:
        """Prompt for initial view analysis"""
        return f"""You are analyzing a 3D CAPTCHA image. Your task is to identify ALL visible alphanumeric characters (letters, numbers, symbols).

**Current Memory State:**
- Total observations so far: {memory_state['total_observations']}
- Characters seen in previous views: {memory_state['characters_seen']}

**Instructions:**
1. Carefully examine the image for any text characters (letters A-Z, numbers 0-9, symbols @#$%&*+=)
2. Some characters may be partially rotated or at unusual angles
3. Ignore background textures and focus only on 3D text objects
4. List ONLY the characters you can see CLEARLY (>80% visible)
5. For ambiguous characters, note them separately

**Output Format (JSON):**
{{
  "clear_characters": ["A", "B", "C"],
  "ambiguous_characters": ["? (could be Q)", "8 (or B)"],
  "total_count": 5,
  "notes": "Brief description of what you see"
}}

Respond ONLY with valid JSON, no additional text."""

    @staticmethod
    def reasoning_prompt(memory_state: dict, iteration: int) -> str:
        """Prompt for decision making with reasoning"""
        char_counts = memory_state['character_counts']
        
        return f"""You are solving a 3D CAPTCHA that asks: "Find the repeated character and enter it"

**Current Observations (Iteration {iteration}):**
- Character frequencies across all views: {char_counts}
- Total views analyzed: {memory_state['total_observations']}

**Task:**
Analyze the data using chain-of-thought reasoning:

**Step 1: Identify Candidates**
Which character(s) appear most frequently? (The duplicate should appear AT LEAST twice)

**Step 2: Evaluate Confidence**
- If one character appears significantly more than others (2+ times) → High confidence
- If multiple characters appear equally → Need more views
- Consider: Some views may miss occluded characters

**Step 3: Decision**
Based on the evidence, should we:
- SOLVE: We have high confidence (>85%) in the answer
- EXPLORE: We need more views to disambiguate

**Step 4: Next Action** (if EXPLORE)
Suggest which rotation would be most informative:
- "up" / "down" / "left" / "right"

**Output Format (JSON):**
{{
  "reasoning": "Step-by-step analysis",
  "candidate_duplicate": "A",
  "confidence": 0.9,
  "decision": "solve" or "explore",
  "next_rotation": "left" (if exploring),
  "evidence_summary": "Why this is the answer"
}}

Respond ONLY with valid JSON."""

    @staticmethod
    def final_verification_prompt(candidate: str, memory_state: dict) -> str:
        """Final sanity check before submitting"""
        return f"""Final verification before submitting answer to CAPTCHA.

**Proposed Answer:** {candidate}

**Evidence:**
{memory_state['character_counts']}

**Question:** Is '{candidate}' the character that appears MOST FREQUENTLY (the duplicate)?

**Verification Checklist:**
1. Does it appear at least 2 times? (Required for duplicate)
2. Does it appear MORE than any other character?
3. Is there any ambiguity or alternative interpretation?

**Output Format (JSON):**
{{
  "verified": true/false,
  "confidence": 0.95,
  "final_answer": "{candidate}",
  "concerns": "Any doubts or issues"
}}

Respond ONLY with valid JSON."""