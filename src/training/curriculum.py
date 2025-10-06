"""
Curriculum learning manager for progressive difficulty scaling.
"""

import logging
from typing import Dict, List, Any, Optional
import numpy as np

logger = logging.getLogger(__name__)


class CurriculumManager:
    """
    Manages curriculum learning progression for Monday.com RL training.
    """
    
    def __init__(self):
        self.current_level = 1
        self.max_level = 10
        self.performance_history = []
        self.level_thresholds = {
            1: {'min_reward': 5.0, 'min_completion': 0.5},
            2: {'min_reward': 8.0, 'min_completion': 0.6},
            3: {'min_reward': 12.0, 'min_completion': 0.7},
            4: {'min_reward': 15.0, 'min_completion': 0.75},
            5: {'min_reward': 18.0, 'min_completion': 0.8},
            6: {'min_reward': 20.0, 'min_completion': 0.82},
            7: {'min_reward': 22.0, 'min_completion': 0.85},
            8: {'min_reward': 24.0, 'min_completion': 0.87},
            9: {'min_reward': 26.0, 'min_completion': 0.9},
            10: {'min_reward': 28.0, 'min_completion': 0.92}
        }
        
        logger.info("Initialized CurriculumManager")
    
    def should_advance_level(self, performance: Dict[str, float], patience: int = 3) -> bool:
        """
        Determine if the curriculum should advance to the next level.
        
        Args:
            performance: Current performance metrics
            patience: Number of evaluations to wait before advancing
            
        Returns:
            True if should advance, False otherwise
        """
        if self.current_level >= self.max_level:
            return False
        
        # Add current performance to history
        self.performance_history.append({
            'level': self.current_level,
            'performance': performance
        })
        
        # Get threshold for current level
        threshold = self.level_thresholds.get(self.current_level, {})
        min_reward = threshold.get('min_reward', 0)
        min_completion = threshold.get('min_completion', 0)
        
        # Check if current performance meets threshold
        current_reward = performance.get('mean_reward', 0)
        current_completion = performance.get('mean_completion_rate', 0)
        
        meets_threshold = (current_reward >= min_reward and 
                          current_completion >= min_completion)
        
        if not meets_threshold:
            return False
        
        # Check consistency over recent evaluations
        recent_performances = [
            p for p in self.performance_history[-patience:] 
            if p['level'] == self.current_level
        ]
        
        if len(recent_performances) < patience:
            return False
        
        # All recent performances should meet threshold
        consistent_performance = all(
            p['performance'].get('mean_reward', 0) >= min_reward and
            p['performance'].get('mean_completion_rate', 0) >= min_completion
            for p in recent_performances
        )
        
        return consistent_performance
    
    def advance_level(self) -> int:
        """Advance to the next curriculum level."""
        if self.current_level < self.max_level:
            self.current_level += 1
            logger.info(f"Advanced to curriculum level {self.current_level}")
        
        return self.current_level
    
    def get_level_config(self, level: Optional[int] = None) -> Dict[str, Any]:
        """Get configuration for a specific curriculum level."""
        target_level = level or self.current_level
        
        # Base configuration
        config = {
            'num_users': min(3 + target_level, 10),
            'num_boards': min(1 + target_level // 2, 5),
            'max_complexity': min(5 + target_level * 0.5, 10),
            'dependency_probability': min(0.1 + target_level * 0.05, 0.5),
            'task_variety': min(5 + target_level, 15)
        }
        
        # Level-specific adjustments
        if target_level <= 2:
            # Beginner levels: simple scenarios
            config.update({
                'priority_distribution': {'Low': 0.6, 'Medium': 0.3, 'High': 0.1, 'Critical': 0.0},
                'skill_match_importance': 0.3,
                'deadline_pressure': 0.2
            })
        elif target_level <= 5:
            # Intermediate levels: balanced scenarios
            config.update({
                'priority_distribution': {'Low': 0.3, 'Medium': 0.4, 'High': 0.25, 'Critical': 0.05},
                'skill_match_importance': 0.6,
                'deadline_pressure': 0.5
            })
        elif target_level <= 8:
            # Advanced levels: complex scenarios
            config.update({
                'priority_distribution': {'Low': 0.2, 'Medium': 0.3, 'High': 0.4, 'Critical': 0.1},
                'skill_match_importance': 0.8,
                'deadline_pressure': 0.7
            })
        else:
            # Expert levels: very complex scenarios
            config.update({
                'priority_distribution': {'Low': 0.1, 'Medium': 0.2, 'High': 0.5, 'Critical': 0.2},
                'skill_match_importance': 1.0,
                'deadline_pressure': 0.9
            })
        
        return config
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get summary of performance across all levels."""
        if not self.performance_history:
            return {"message": "No performance history available"}
        
        # Group by level
        level_performances = {}
        for entry in self.performance_history:
            level = entry['level']
            if level not in level_performances:
                level_performances[level] = []
            level_performances[level].append(entry['performance'])
        
        # Calculate statistics for each level
        summary = {}
        for level, performances in level_performances.items():
            rewards = [p.get('mean_reward', 0) for p in performances]
            completions = [p.get('mean_completion_rate', 0) for p in performances]
            
            summary[f'level_{level}'] = {
                'num_evaluations': len(performances),
                'mean_reward': np.mean(rewards),
                'std_reward': np.std(rewards),
                'best_reward': np.max(rewards),
                'mean_completion_rate': np.mean(completions),
                'best_completion_rate': np.max(completions),
                'threshold_met': self._check_threshold_met(level, performances[-1] if performances else {})
            }
        
        summary['overall'] = {
            'current_level': self.current_level,
            'max_level_reached': max(level_performances.keys()) if level_performances else 1,
            'total_evaluations': len(self.performance_history)
        }
        
        return summary
    
    def _check_threshold_met(self, level: int, performance: Dict[str, float]) -> bool:
        """Check if performance meets threshold for a given level."""
        threshold = self.level_thresholds.get(level, {})
        min_reward = threshold.get('min_reward', 0)
        min_completion = threshold.get('min_completion', 0)
        
        current_reward = performance.get('mean_reward', 0)
        current_completion = performance.get('mean_completion_rate', 0)
        
        return current_reward >= min_reward and current_completion >= min_completion
    
    def reset(self):
        """Reset curriculum manager to initial state."""
        self.current_level = 1
        self.performance_history = []
        logger.info("Reset curriculum manager")
    
    def save_state(self, filepath: str):
        """Save curriculum manager state to file."""
        import json
        
        state = {
            'current_level': self.current_level,
            'max_level': self.max_level,
            'performance_history': self.performance_history,
            'level_thresholds': self.level_thresholds
        }
        
        with open(filepath, 'w') as f:
            json.dump(state, f, indent=2)
        
        logger.info(f"Saved curriculum state to {filepath}")
    
    def load_state(self, filepath: str):
        """Load curriculum manager state from file."""
        import json
        
        try:
            with open(filepath, 'r') as f:
                state = json.load(f)
            
            self.current_level = state.get('current_level', 1)
            self.max_level = state.get('max_level', 10)
            self.performance_history = state.get('performance_history', [])
            self.level_thresholds = state.get('level_thresholds', self.level_thresholds)
            
            logger.info(f"Loaded curriculum state from {filepath}")
        except FileNotFoundError:
            logger.warning(f"Curriculum state file not found: {filepath}")
        except Exception as e:
            logger.error(f"Error loading curriculum state: {e}")
