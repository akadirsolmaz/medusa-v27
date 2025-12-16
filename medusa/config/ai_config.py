"""
AI Configuration Module
"""

from enum import Enum

class LSTMMode(Enum):
    DISABLED = "disabled"
    INFERENCE_ONLY = "inference_only"
    HYBRID = "hybrid"
    TRAINING = "training"

class AIConfig:
    """AI configuration"""
    
    def __init__(self):
        self.enabled = True
        self.mode = LSTMMode.HYBRID
        self.adaptive_weighting = True
        self.min_confidence_threshold = 0.3
        self.max_confidence_threshold = 0.8
        
    def calculate_alpha_weight(self, confidence, loss):
        """Calculate alpha weight for hybrid signal"""
        if confidence > 0.7 and loss < 0.1:
            return 0.8
        elif confidence > 0.4:
            return 0.5
        else:
            return 0.2
