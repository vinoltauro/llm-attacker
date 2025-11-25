class GeminiPrompts:
    """Prompt templates for Gemini 3 reasoning"""
    
    # src/prompts/gemini_prompts.py

    @staticmethod
    def initial_analysis_prompt(memory_state: dict) -> str:
        """Prompt for spatial tracking"""
        return """You are the vision system for a robot. Analyze this CAPTCHA frame.
        
        Task: Identify every character and its horizontal position (x-axis centroid).
        - x=0.0 is the far left edge.
        - x=1.0 is the far right edge.
        
        Output JSON format (NO markdown):
        {
          "detections": [
             {"char": "A", "x": 0.15, "confidence": 0.9}, 
             {"char": "B", "x": 0.50, "confidence": 0.95},
             {"char": "A", "x": 0.85, "confidence": 0.8} 
          ]
        }
        
        Rules:
        1. If a character is partially visible but identifiable, include it.
        2. If the SAME character appears twice in this SINGLE image, list both entries separately.
        """
    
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