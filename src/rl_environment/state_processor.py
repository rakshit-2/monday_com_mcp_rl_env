"""
State processor for converting Monday.com data to RL observation vectors.
"""

import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class StateProcessor:
    """
    Processes Monday.com scenario data into normalized observation vectors for RL.
    """
    
    def __init__(self):
        self.feature_normalizers = {
            'complexity': 10.0,  # Max complexity score
            'workload': 100.0,   # Max workload units
            'capacity': 10.0,    # Max capacity hours
            'days': 30.0,        # Max days for normalization
            'count': 50.0        # Max count for various metrics
        }
    
    def process_state(
        self,
        scenario: Dict[str, Any],
        pending_tasks: List[Dict],
        current_step: int,
        max_steps: int
    ) -> np.ndarray:
        """
        Convert scenario state to normalized observation vector.
        
        Returns:
            Normalized observation vector of shape (obs_dim,)
        """
        features = []
        
        # 1. Board-level metrics
        board_features = self._extract_board_features(scenario["boards"])
        features.extend(board_features)
        
        # 2. User-level metrics
        user_features = self._extract_user_features(scenario["users"], scenario["boards"])
        features.extend(user_features)
        
        # 3. Current task features (if any pending)
        task_features = self._extract_current_task_features(pending_tasks)
        features.extend(task_features)
        
        # 4. Temporal and progress features
        temporal_features = self._extract_temporal_features(current_step, max_steps)
        features.extend(temporal_features)
        
        # Convert to numpy array and ensure proper shape
        observation = np.array(features, dtype=np.float32)
        
        # Clip values to [0, 1] range
        observation = np.clip(observation, 0.0, 1.0)
        
        return observation
    
    def _extract_board_features(self, boards: List) -> List[float]:
        """Extract normalized features from boards."""
        features = []
        
        for board in boards[:5]:  # Limit to first 5 boards
            # Count items by status
            status_counts = {"New": 0, "In Progress": 0, "Review": 0, "Done": 0, "Blocked": 0}
            total_items = 0
            overdue_count = 0
            
            for group in board.groups:
                for item in group.items:
                    total_items += 1
                    
                    # Get status
                    status = "New"
                    for cv in item.column_values:
                        if cv.id == "status":
                            status = cv.text or "New"
                            break
                    
                    if status in status_counts:
                        status_counts[status] += 1
                    
                    # Check if overdue
                    due_date = None
                    for cv in item.column_values:
                        if cv.id == "date" and cv.value:
                            try:
                                if isinstance(cv.value, dict) and "date" in cv.value:
                                    due_date = datetime.strptime(cv.value["date"], "%Y-%m-%d")
                                elif isinstance(cv.value, str):
                                    due_date = datetime.strptime(cv.value, "%Y-%m-%d")
                            except:
                                pass
                            break
                    
                    if due_date and due_date < datetime.now() and status not in ["Done"]:
                        overdue_count += 1
            
            # Normalize counts
            normalizer = max(1, total_items)
            board_features = [
                status_counts["New"] / normalizer,
                status_counts["In Progress"] / normalizer,
                status_counts["Review"] / normalizer,
                status_counts["Done"] / normalizer,
                overdue_count / normalizer
            ]
            
            features.extend(board_features)
        
        # Pad with zeros if fewer than 5 boards
        while len(features) < 25:  # 5 boards * 5 features each
            features.append(0.0)
        
        return features[:25]  # Ensure exactly 25 features
    
    def _extract_user_features(self, users: List, boards: List) -> List[float]:
        """Extract normalized features for each user."""
        features = []
        
        # Calculate workloads and task assignments
        user_workloads = {}
        user_task_counts = {}
        user_avg_complexity = {}
        
        for user in users:
            workload = 0.0
            task_count = 0
            total_complexity = 0.0
            
            for board in boards:
                for group in board.groups:
                    for item in group.items:
                        # Check if assigned to this user
                        assigned = False
                        for cv in item.column_values:
                            if (cv.id == "people" and 
                                isinstance(cv.value, dict) and 
                                cv.value.get("personsAndTeams")):
                                person_data = cv.value["personsAndTeams"][0]
                                if person_data.get("id") == user.id:
                                    assigned = True
                                    break
                        
                        if assigned:
                            workload += item.complexity_score
                            task_count += 1
                            total_complexity += item.complexity_score
            
            user_workloads[user.id] = workload
            user_task_counts[user.id] = task_count
            user_avg_complexity[user.id] = total_complexity / max(1, task_count)
        
        # Extract features for each user (limit to first 8 users)
        for user in users[:8]:
            workload = user_workloads.get(user.id, 0.0)
            task_count = user_task_counts.get(user.id, 0)
            avg_complexity = user_avg_complexity.get(user.id, 0.0)
            capacity_utilization = workload / user.capacity_hours
            
            user_features = [
                workload / self.feature_normalizers['workload'],
                capacity_utilization,
                task_count / self.feature_normalizers['count'],
                avg_complexity / self.feature_normalizers['complexity']
            ]
            
            features.extend(user_features)
        
        # Pad with zeros if fewer than 8 users
        while len(features) < 32:  # 8 users * 4 features each
            features.append(0.0)
        
        return features[:32]  # Ensure exactly 32 features
    
    def _extract_current_task_features(self, pending_tasks: List[Dict]) -> List[float]:
        """Extract features for the current task to be assigned."""
        if not pending_tasks:
            return [0.0] * 10  # Return zeros if no pending tasks
        
        current_task = pending_tasks[0]
        item = current_task["item"]
        
        # Basic task features
        complexity = item.complexity_score / self.feature_normalizers['complexity']
        dependency_count = len(item.dependencies) / 5.0  # Normalize by max expected dependencies
        
        # Priority level (extract from column values)
        priority_level = 0.0
        for cv in item.column_values:
            if cv.id == "priority":
                priority_text = cv.text or "Low"
                priority_map = {"Low": 0.25, "Medium": 0.5, "High": 0.75, "Critical": 1.0}
                priority_level = priority_map.get(priority_text, 0.25)
                break
        
        # Task age (days since creation)
        task_age = 0.0
        if item.created_at:
            age_days = (datetime.now() - item.created_at).days
            task_age = min(age_days / self.feature_normalizers['days'], 1.0)
        
        # Skill requirements (simplified - check if task name contains skill keywords)
        skill_requirements = [0.0] * 4  # frontend, backend, design, qa
        task_name_lower = item.name.lower()
        if any(word in task_name_lower for word in ["ui", "frontend", "react", "css"]):
            skill_requirements[0] = 1.0
        if any(word in task_name_lower for word in ["backend", "api", "database", "server"]):
            skill_requirements[1] = 1.0
        if any(word in task_name_lower for word in ["design", "ux", "ui", "mockup"]):
            skill_requirements[2] = 1.0
        if any(word in task_name_lower for word in ["test", "qa", "bug", "fix"]):
            skill_requirements[3] = 1.0
        
        # Urgency indicator (based on due date if available)
        urgency = 0.0
        for cv in item.column_values:
            if cv.id == "date" and cv.value:
                try:
                    if isinstance(cv.value, dict) and "date" in cv.value:
                        due_date = datetime.strptime(cv.value["date"], "%Y-%m-%d")
                    elif isinstance(cv.value, str):
                        due_date = datetime.strptime(cv.value, "%Y-%m-%d")
                    else:
                        continue
                    
                    days_until_due = (due_date - datetime.now()).days
                    if days_until_due <= 0:
                        urgency = 1.0  # Overdue
                    elif days_until_due <= 3:
                        urgency = 0.8  # Very urgent
                    elif days_until_due <= 7:
                        urgency = 0.6  # Urgent
                    else:
                        urgency = max(0.0, 1.0 - days_until_due / 30.0)
                except:
                    pass
                break
        
        features = [
            complexity,
            dependency_count,
            priority_level,
            task_age,
            urgency,
            *skill_requirements  # Unpack the 4 skill requirement features
        ]
        
        return features[:10]  # Ensure exactly 10 features
    
    def _extract_temporal_features(self, current_step: int, max_steps: int) -> List[float]:
        """Extract temporal and progress features."""
        now = datetime.now()
        
        features = [
            current_step / max_steps,  # Episode progress
            now.weekday() / 6.0,       # Day of week (0-6 normalized)
            now.hour / 23.0,           # Hour of day (0-23 normalized)
            (now.day - 1) / 30.0,      # Day of month (1-31 normalized to 0-30)
            min(current_step / 10.0, 1.0)  # Early episode indicator
        ]
        
        return features
    
    def get_feature_names(self) -> List[str]:
        """Get human-readable names for all features."""
        names = []
        
        # Board features (5 boards * 5 features)
        for i in range(5):
            names.extend([
                f"board_{i}_new_ratio",
                f"board_{i}_in_progress_ratio",
                f"board_{i}_review_ratio",
                f"board_{i}_done_ratio",
                f"board_{i}_overdue_ratio"
            ])
        
        # User features (8 users * 4 features)
        for i in range(8):
            names.extend([
                f"user_{i}_workload",
                f"user_{i}_capacity_utilization",
                f"user_{i}_task_count",
                f"user_{i}_avg_complexity"
            ])
        
        # Current task features
        names.extend([
            "current_task_complexity",
            "current_task_dependencies",
            "current_task_priority",
            "current_task_age",
            "current_task_urgency",
            "current_task_needs_frontend",
            "current_task_needs_backend",
            "current_task_needs_design",
            "current_task_needs_qa"
        ])
        
        # Temporal features
        names.extend([
            "episode_progress",
            "day_of_week",
            "hour_of_day",
            "day_of_month",
            "early_episode_indicator"
        ])
        
        return names
    
    def get_observation_dim(self) -> int:
        """Get the total dimension of the observation space."""
        return len(self.get_feature_names())
