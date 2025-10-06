"""
Reward functions for Monday.com RL environment.
"""

import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class RewardCalculator:
    """
    Calculates multi-objective rewards for task assignment actions.
    """
    
    def __init__(self):
        # Reward weights for different objectives
        self.weights = {
            'workload_balance': 0.25,
            'skill_match': 0.20,
            'deadline_realism': 0.20,
            'priority_alignment': 0.15,
            'capacity_utilization': 0.10,
            'dependency_handling': 0.10
        }
        
        # Penalty weights
        self.penalties = {
            'overload': -10.0,
            'skill_mismatch': -5.0,
            'unrealistic_deadline': -8.0,
            'capacity_waste': -3.0
        }
    
    def calculate_reward(
        self,
        item: Any,
        assignee: Any,
        deadline: datetime,
        priority: str,
        current_workloads: Dict[int, float],
        team_capacity: Dict[int, float]
    ) -> Dict[str, float]:
        """
        Calculate comprehensive reward for a task assignment action.
        
        Returns:
            Dictionary of reward components
        """
        rewards = {}
        
        # 1. Workload balance reward
        rewards['workload_balance'] = self._calculate_workload_balance_reward(
            assignee.id, item.complexity_score, current_workloads, team_capacity
        )
        
        # 2. Skill match reward
        rewards['skill_match'] = self._calculate_skill_match_reward(
            item, assignee
        )
        
        # 3. Deadline realism reward
        rewards['deadline_realism'] = self._calculate_deadline_realism_reward(
            item, deadline, assignee
        )
        
        # 4. Priority alignment reward
        rewards['priority_alignment'] = self._calculate_priority_alignment_reward(
            item, priority, deadline
        )
        
        # 5. Capacity utilization reward
        rewards['capacity_utilization'] = self._calculate_capacity_utilization_reward(
            assignee, item.complexity_score, current_workloads, team_capacity
        )
        
        # 6. Dependency handling reward
        rewards['dependency_handling'] = self._calculate_dependency_handling_reward(
            item, assignee
        )
        
        # Apply weights to rewards
        weighted_rewards = {}
        for component, reward in rewards.items():
            weighted_rewards[component] = reward * self.weights.get(component, 1.0)
        
        return weighted_rewards
    
    def _calculate_workload_balance_reward(
        self,
        assignee_id: int,
        task_complexity: float,
        current_workloads: Dict[int, float],
        team_capacity: Dict[int, float]
    ) -> float:
        """Calculate reward based on workload balance after assignment."""
        # Calculate new workloads after assignment
        new_workloads = current_workloads.copy()
        new_workloads[assignee_id] = new_workloads.get(assignee_id, 0) + task_complexity
        
        # Calculate utilization rates
        utilization_rates = []
        for user_id, capacity in team_capacity.items():
            workload = new_workloads.get(user_id, 0)
            utilization = workload / capacity
            utilization_rates.append(utilization)
        
        # Reward lower variance (better balance)
        variance = np.var(utilization_rates)
        balance_reward = max(0, 10 - variance * 20)  # Scale variance penalty
        
        # Penalty for overloading
        assignee_utilization = new_workloads[assignee_id] / team_capacity[assignee_id]
        if assignee_utilization > 1.0:
            overload_penalty = (assignee_utilization - 1.0) * self.penalties['overload']
            balance_reward += overload_penalty
        
        return balance_reward
    
    def _calculate_skill_match_reward(self, item: Any, assignee: Any) -> float:
        """Calculate reward based on skill match between task and assignee."""
        # Extract required skills from task name and description
        required_skills = self._extract_required_skills(item)
        
        # Calculate skill match score
        if not required_skills:
            return 5.0  # Neutral reward if no specific skills required
        
        match_score = 0.0
        for skill in required_skills:
            if skill in assignee.skills:
                match_score += 1.0
        
        # Normalize by number of required skills
        skill_match_ratio = match_score / len(required_skills)
        
        # Convert to reward (0-10 scale)
        reward = skill_match_ratio * 10
        
        # Apply penalty for significant skill mismatch
        if skill_match_ratio < 0.3:
            reward += self.penalties['skill_mismatch']
        
        return reward
    
    def _extract_required_skills(self, item: Any) -> List[str]:
        """Extract required skills from task name and content."""
        task_text = (item.name + " " + getattr(item, 'description', '')).lower()
        
        skill_keywords = {
            'frontend': ['ui', 'frontend', 'react', 'vue', 'angular', 'css', 'html', 'javascript'],
            'backend': ['backend', 'api', 'server', 'database', 'sql', 'python', 'java', 'node'],
            'design': ['design', 'ux', 'ui', 'mockup', 'wireframe', 'figma', 'sketch'],
            'qa': ['test', 'qa', 'quality', 'bug', 'automation', 'selenium'],
            'devops': ['deploy', 'docker', 'kubernetes', 'aws', 'cloud', 'ci/cd', 'jenkins'],
            'mobile': ['mobile', 'ios', 'android', 'react-native', 'flutter'],
            'data': ['data', 'analytics', 'ml', 'ai', 'pandas', 'numpy', 'sql']
        }
        
        required_skills = []
        for skill, keywords in skill_keywords.items():
            if any(keyword in task_text for keyword in keywords):
                required_skills.append(skill)
        
        return required_skills
    
    def _calculate_deadline_realism_reward(
        self, 
        item: Any, 
        deadline: datetime, 
        assignee: Any
    ) -> float:
        """Calculate reward based on deadline realism."""
        # Estimate required time based on complexity and assignee capacity
        estimated_days = item.complexity_score / (assignee.capacity_hours / 8.0)  # Convert to days
        
        # Calculate actual days until deadline
        days_until_deadline = (deadline - datetime.now()).days
        
        # Ideal range: estimated_days to estimated_days * 1.5
        ideal_min = estimated_days
        ideal_max = estimated_days * 1.5
        
        if ideal_min <= days_until_deadline <= ideal_max:
            # Perfect timing
            reward = 10.0
        elif days_until_deadline < ideal_min:
            # Too tight deadline
            ratio = days_until_deadline / ideal_min
            reward = ratio * 10.0
            if ratio < 0.5:  # Very unrealistic
                reward += self.penalties['unrealistic_deadline']
        else:
            # Too loose deadline (waste of time)
            excess_ratio = (days_until_deadline - ideal_max) / ideal_max
            reward = max(2.0, 10.0 - excess_ratio * 5.0)
        
        return reward
    
    def _calculate_priority_alignment_reward(
        self, 
        item: Any, 
        priority: str, 
        deadline: datetime
    ) -> float:
        """Calculate reward based on priority-deadline alignment."""
        days_until_deadline = (deadline - datetime.now()).days
        
        # Priority-deadline alignment matrix
        alignment_scores = {
            'Critical': {
                'range': (0, 3),    # Should be done within 3 days
                'optimal': 1
            },
            'High': {
                'range': (1, 7),    # Should be done within a week
                'optimal': 3
            },
            'Medium': {
                'range': (3, 14),   # Should be done within 2 weeks
                'optimal': 7
            },
            'Low': {
                'range': (7, 30),   # Can be done within a month
                'optimal': 14
            }
        }
        
        if priority not in alignment_scores:
            return 5.0  # Neutral reward
        
        priority_config = alignment_scores[priority]
        min_days, max_days = priority_config['range']
        optimal_days = priority_config['optimal']
        
        if min_days <= days_until_deadline <= max_days:
            # Within acceptable range
            distance_from_optimal = abs(days_until_deadline - optimal_days)
            reward = max(5.0, 10.0 - distance_from_optimal * 0.5)
        else:
            # Outside acceptable range
            if days_until_deadline < min_days:
                # Too urgent for priority level
                reward = 3.0
            else:
                # Not urgent enough for priority level
                reward = 2.0
        
        return reward
    
    def _calculate_capacity_utilization_reward(
        self,
        assignee: Any,
        task_complexity: float,
        current_workloads: Dict[int, float],
        team_capacity: Dict[int, float]
    ) -> float:
        """Calculate reward based on optimal capacity utilization."""
        current_workload = current_workloads.get(assignee.id, 0)
        new_workload = current_workload + task_complexity
        capacity = team_capacity[assignee.id]
        
        utilization = new_workload / capacity
        
        # Optimal utilization is around 80-90%
        if 0.8 <= utilization <= 0.9:
            reward = 10.0
        elif 0.7 <= utilization < 0.8:
            reward = 8.0
        elif 0.9 < utilization <= 1.0:
            reward = 6.0
        elif utilization > 1.0:
            # Overutilization penalty
            reward = max(-5.0, 5.0 - (utilization - 1.0) * 10)
        else:
            # Underutilization
            reward = utilization * 10  # Linear reward up to 70%
            if utilization < 0.3:
                reward += self.penalties['capacity_waste']
        
        return reward
    
    def _calculate_dependency_handling_reward(self, item: Any, assignee: Any) -> float:
        """Calculate reward based on dependency handling capability."""
        if not item.dependencies:
            return 5.0  # Neutral reward for tasks without dependencies
        
        # Higher reward for experienced team members handling complex dependencies
        dependency_complexity = len(item.dependencies)
        
        # Assume senior team members (with more skills) can handle dependencies better
        assignee_experience = len(assignee.skills)
        
        if assignee_experience >= dependency_complexity:
            # Well-matched for handling dependencies
            reward = 8.0 + min(2.0, dependency_complexity * 0.5)
        else:
            # May struggle with dependencies
            reward = max(2.0, 8.0 - (dependency_complexity - assignee_experience) * 1.5)
        
        return reward
    
    def calculate_terminal_reward(
        self,
        episode_metrics: Dict[str, Any],
        completion_rate: float,
        workload_variance: float
    ) -> float:
        """Calculate terminal reward at the end of an episode."""
        terminal_reward = 0.0
        
        # Completion bonus
        if completion_rate >= 0.9:
            terminal_reward += 50.0
        elif completion_rate >= 0.7:
            terminal_reward += 30.0
        elif completion_rate >= 0.5:
            terminal_reward += 10.0
        
        # Workload balance bonus
        if workload_variance < 0.1:
            terminal_reward += 20.0
        elif workload_variance < 0.2:
            terminal_reward += 10.0
        
        # Efficiency bonus (high average reward per action)
        avg_reward = episode_metrics.get('avg_reward_per_action', 0)
        if avg_reward > 8.0:
            terminal_reward += 15.0
        elif avg_reward > 6.0:
            terminal_reward += 8.0
        
        return terminal_reward
    
    def get_reward_info(self, reward_components: Dict[str, float]) -> Dict[str, Any]:
        """Get detailed information about reward components."""
        total_reward = sum(reward_components.values())
        
        info = {
            'total_reward': total_reward,
            'components': reward_components,
            'dominant_component': max(reward_components.items(), key=lambda x: abs(x[1])),
            'positive_components': {k: v for k, v in reward_components.items() if v > 0},
            'negative_components': {k: v for k, v in reward_components.items() if v < 0}
        }
        
        return info
