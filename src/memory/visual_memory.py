from collections import Counter, defaultdict
from typing import List, Dict, Optional
from dataclasses import dataclass, field
from src.utils.logger import log

@dataclass
class ObservationRecord:
    """Single observation from a view"""
    iteration: int
    rotation: str  # "up", "down", "left", "right", "initial"
    characters: List[str]
    confidence: float
    screenshot_path: Optional[str] = None

@dataclass
class VisualWorkingMemory:
    """Manages observations across multiple views"""
    observations: List[ObservationRecord] = field(default_factory=list)
    character_counts: Counter = field(default_factory=Counter)
    
    def add_observation(self, observation: ObservationRecord):
        """Add a new observation"""
        self.observations.append(observation)
        
        # Update character counts
        for char in observation.characters:
            self.character_counts[char] += 1
        
        log.info(f"Added observation: {len(observation.characters)} chars at iteration {observation.iteration}")
    
    # In src/memory/visual_memory.py

    def get_most_common_character(self) -> Optional[str]:
        if not self.character_counts:
            return None
        
        # Get the top candidate
        most_common = self.character_counts.most_common(1)
        if most_common:
            char, count = most_common[0]
            
            # NEW RULE: Must be seen at least 3 times to be "sure"
            if count < 3:
                log.warning(f"Candidate '{char}' only seen {count} times - insufficient evidence.")
                return None
                
            log.info(f"Most common character: '{char}' (appeared {count} times)")
            return char
        return None
    
    def get_character_frequency(self, char: str) -> int:
        """Get how many times a character was observed"""
        return self.character_counts.get(char, 0)
    
    def get_all_characters(self) -> List[str]:
        """Get unique characters seen across all views"""
        return list(self.character_counts.keys())
    
    def get_state_summary(self) -> Dict:
        """Get current memory state for Gemini prompt"""
        return {
            "total_observations": len(self.observations),
            "unique_characters": len(self.character_counts),
            "character_counts": dict(self.character_counts.most_common()),
            "characters_seen": list(self.character_counts.keys())
        }
    
    def get_ambiguous_characters(self, threshold: int = 1) -> List[str]:
        """Characters seen only once or twice (likely occluded in other views)"""
        return [char for char, count in self.character_counts.items() if count <= threshold]
    
    def get_confidence_level(self) -> float:
        """Estimate confidence based on observation consistency"""
        if not self.character_counts:
            return 0.0
        
        # If we have a clear winner (appears 2+ times more than second place)
        most_common = self.character_counts.most_common(2)
        
        if len(most_common) == 1:
            return 0.9  # Only one candidate
        
        first_count = most_common[0][1]
        second_count = most_common[1][1]
        
        if first_count >= second_count + 2:
            return 0.95  # Clear winner
        elif first_count > second_count:
            return 0.7   # Moderate confidence
        else:
            return 0.5   # Uncertain