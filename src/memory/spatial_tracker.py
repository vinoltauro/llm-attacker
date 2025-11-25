# src/memory/spatial_tracker.py
from collections import defaultdict
from src.utils.logger import log

class ObjectTracker:
    def __init__(self):
        # Stores active tracks: { track_id: {'char': 'A', 'last_x': 0.5, 'missed_frames': 0} }
        self.tracks = {} 
        self.next_track_id = 0
        self.confirmed_counts = defaultdict(int) # { 'A': 1 }
        
    def update(self, detections: list):
        """
        detections: list of dicts {'char': 'A', 'x': 0.5}
        """
        # 1. Prediction Step (Optional but helpful: objects shift slightly)
        # For now, we use a wide tolerance because rotation shift varies by depth
        MATCH_TOLERANCE = 0.25 
        
        used_detections = set()
        active_track_ids = set()
        
        # 2. Matching Step: Try to match new detections to existing tracks
        for track_id, track in self.tracks.items():
            best_match_idx = -1
            min_dist = 100
            
            for i, det in enumerate(detections):
                if i in used_detections: continue
                if det['char'] != track['char']: continue
                
                dist = abs(det['x'] - track['last_x'])
                if dist < min_dist and dist < MATCH_TOLERANCE:
                    min_dist = dist
                    best_match_idx = i
            
            if best_match_idx != -1:
                # Update existing track
                self.tracks[track_id]['last_x'] = detections[best_match_idx]['x']
                self.tracks[track_id]['missed_frames'] = 0
                used_detections.add(best_match_idx)
                active_track_ids.add(track_id)
            else:
                # Track lost temporarily (maybe occluded)
                self.tracks[track_id]['missed_frames'] += 1
                if self.tracks[track_id]['missed_frames'] < 5: # Keep memory for 5 frames
                    active_track_ids.add(track_id)
        
        # 3. New Track Creation
        for i, det in enumerate(detections):
            if i not in used_detections:
                # It's a new object!
                self.tracks[self.next_track_id] = {
                    'char': det['char'], 
                    'last_x': det['x'], 
                    'missed_frames': 0
                }
                log.info(f"🆕 New Object Found: {det['char']} (ID: {self.next_track_id}) at x={det['x']}")
                self.next_track_id += 1
        
        # 4. Prune dead tracks
        self.tracks = {k: v for k, v in self.tracks.items() if v['missed_frames'] < 5}

    def get_winner(self):
        # Count distinct physical objects per character
        counts = defaultdict(int)
        for t in self.tracks.values():
            counts[t['char']] += 1
            
        # Win condition: Any character with >= 2 DISTINCT tracks
        for char, count in counts.items():
            if count >= 2:
                return char
        return None