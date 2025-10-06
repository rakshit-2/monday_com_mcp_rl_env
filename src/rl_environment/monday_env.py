"""
Monday.com RL Environment using Gymnasium.
"""

import os
import gymnasium as gym
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import logging

from ..monday_api import MondayWrapper, MondaySimulator
from .state_processor import StateProcessor
from .reward_functions import RewardCalculator

logger = logging.getLogger(__name__)


class MondayEnv(gym.Env):
    """
    Gymnasium environment for Monday.com task management optimization.
    
    The agent learns to:
    - Assign tasks to team members optimally
    - Set realistic deadlines
    - Update task statuses
    - Balance team workloads
    """
    
    metadata = {"render_modes": ["human", "rgb_array"], "render_fps": 4}
    
    def __init__(
        self,
        api_token: Optional[str] = None,
        simulate: bool = True,
        max_steps: int = 50,
        num_users: int = 8,
        num_boards: int = 3,
        curriculum_level: int = 1,
        seed: Optional[int] = None
    ):
        super().__init__()
        
        # Environment configuration
        self.api_token = api_token or os.getenv('MONDAY_API_TOKEN')
        self.simulate = simulate
        self.max_steps = max_steps
        self.num_users = num_users
        self.num_boards = num_boards
        self.curriculum_level = curriculum_level
        
        # Initialize components
        self.monday_wrapper = MondayWrapper(self.api_token, simulate=simulate)
        self.simulator = MondaySimulator(seed=seed)
        self.state_processor = StateProcessor()
        self.reward_calculator = RewardCalculator()
        
        # Environment state
        self.current_step = 0
        self.current_scenario = None
        self.pending_tasks = []
        self.completed_actions = []
        self.episode_metrics = {}
        
        # Define action and observation spaces
        self._setup_spaces()
        
        # Generate initial scenario
        self.reset()
    
    def _setup_spaces(self):
        """Setup action and observation spaces."""
        # Action space: [assignee_id, deadline_offset, priority_level]
        # - assignee_id: 0 to num_users-1 (which user to assign)
        # - deadline_offset: 0 to 30 (days from now)
        # - priority_level: 0 to 3 (Low, Medium, High, Critical)
        self.action_space = gym.spaces.MultiDiscrete([
            self.num_users,  # Assignee selection
            31,              # Deadline offset (0-30 days)
            4                # Priority level (0-3)
        ])
        
        # Observation space: Flattened vector representing current state
        # [board_metrics, user_metrics, task_metrics, temporal_features]
        obs_dim = (
            self.num_boards * 5 +      # Board metrics: [active, in_progress, review, done, overdue]
            self.num_users * 4 +       # User metrics: [workload, capacity_util, task_count, avg_complexity]
            10 +                       # Current task metrics: [complexity, priority, dependencies, etc.]
            5                          # Temporal features: [day_of_week, hour, deadline_pressure, etc.]
        )
        
        self.observation_space = gym.spaces.Box(
            low=0.0,
            high=1.0,
            shape=(obs_dim,),
            dtype=np.float32
        )
    
    def reset(self, seed: Optional[int] = None, options: Optional[Dict] = None) -> Tuple[np.ndarray, Dict]:
        """Reset the environment to initial state."""
        super().reset(seed=seed)
        
        # Generate new scenario based on curriculum level
        self.current_scenario = self.simulator.generate_realistic_scenario(
            num_users=min(3 + self.curriculum_level, self.num_users),
            num_boards=min(1 + self.curriculum_level // 2, self.num_boards)
        )
        
        # Extract pending tasks from scenario
        self.pending_tasks = []
        for board in self.current_scenario["boards"]:
            for group in board.groups:
                for item in group.items:
                    # Only include unassigned or new tasks
                    is_unassigned = True
                    for cv in item.column_values:
                        if cv.id == "people" and cv.value:
                            is_unassigned = False
                            break
                    
                    if is_unassigned or self._get_item_status(item) == "New":
                        self.pending_tasks.append({
                            "item": item,
                            "board_id": item.board_id,
                            "group_id": item.group_id
                        })
        
        # Reset episode state
        self.current_step = 0
        self.completed_actions = []
        self.episode_metrics = {
            "total_reward": 0.0,
            "assignments_made": 0,
            "workload_balance_score": 0.0,
            "on_time_predictions": 0
        }
        
        # Get initial observation
        observation = self._get_observation()
        info = self._get_info()
        
        return observation, info
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, bool, Dict]:
        """Execute one step in the environment."""
        if self.current_step >= self.max_steps or not self.pending_tasks:
            return self._get_observation(), 0.0, True, False, self._get_info()
        
        # Parse action
        assignee_id, deadline_offset, priority_level = action
        
        # Get current task to process
        current_task = self.pending_tasks[0]
        item = current_task["item"]
        
        # Execute action
        reward = self._execute_action(current_task, assignee_id, deadline_offset, priority_level)
        
        # Update state
        self.pending_tasks.pop(0)
        self.current_step += 1
        self.episode_metrics["total_reward"] += reward
        self.episode_metrics["assignments_made"] += 1
        
        # Check if episode is done
        terminated = len(self.pending_tasks) == 0 or self.current_step >= self.max_steps
        truncated = False
        
        # Calculate final metrics if episode is done
        if terminated:
            self._calculate_final_metrics()
        
        observation = self._get_observation()
        info = self._get_info()
        
        return observation, reward, terminated, truncated, info
    
    def _execute_action(self, task: Dict, assignee_id: int, deadline_offset: int, priority_level: int) -> float:
        """Execute the assignment action and calculate reward."""
        item = task["item"]
        board_id = task["board_id"]
        group_id = task["group_id"]
        
        # Get assignee
        users = self.current_scenario["users"]
        if assignee_id >= len(users):
            assignee_id = 0  # Fallback to first user
        
        assignee = users[assignee_id]
        
        # Calculate deadline
        deadline = datetime.now() + timedelta(days=int(deadline_offset))
        
        # Map priority level to text
        priority_map = ["Low", "Medium", "High", "Critical"]
        priority = priority_map[min(priority_level, 3)]
        
        # Update item with assignment
        self._update_item_assignment(item, assignee, deadline, priority)
        
        # Calculate reward
        reward_components = self.reward_calculator.calculate_reward(
            item=item,
            assignee=assignee,
            deadline=deadline,
            priority=priority,
            current_workloads=self._get_current_workloads(),
            team_capacity=self._get_team_capacity()
        )
        
        # Store action for analysis
        action_record = {
            "step": self.current_step,
            "item_id": item.id,
            "item_name": item.name,
            "assignee_id": assignee.id,
            "assignee_name": assignee.name,
            "deadline": deadline.isoformat(),
            "priority": priority,
            "complexity": item.complexity_score,
            "reward_components": reward_components,
            "total_reward": sum(reward_components.values())
        }
        self.completed_actions.append(action_record)
        
        return sum(reward_components.values())
    
    def _update_item_assignment(self, item, assignee, deadline, priority):
        """Update item with new assignment details."""
        # Update or add assignee column
        assignee_updated = False
        for cv in item.column_values:
            if cv.id == "people":
                cv.value = {"personsAndTeams": [{"id": assignee.id, "kind": "person"}]}
                cv.text = assignee.name
                assignee_updated = True
                break
        
        if not assignee_updated:
            from ..monday_api.contracts import MondayColumnValue
            item.column_values.append(MondayColumnValue(
                id="people",
                title="Person",
                text=assignee.name,
                value={"personsAndTeams": [{"id": assignee.id, "kind": "person"}]},
                type="people"
            ))
        
        # Update or add deadline column
        deadline_updated = False
        for cv in item.column_values:
            if cv.id == "date":
                cv.value = {"date": deadline.strftime("%Y-%m-%d")}
                cv.text = deadline.strftime("%Y-%m-%d")
                deadline_updated = True
                break
        
        if not deadline_updated:
            from ..monday_api.contracts import MondayColumnValue
            item.column_values.append(MondayColumnValue(
                id="date",
                title="Due Date",
                text=deadline.strftime("%Y-%m-%d"),
                value={"date": deadline.strftime("%Y-%m-%d")},
                type="date"
            ))
        
        # Update priority
        for cv in item.column_values:
            if cv.id == "priority":
                cv.value = {"labels": [priority]}
                cv.text = priority
                break
        
        # Update status to "In Progress"
        for cv in item.column_values:
            if cv.id == "status":
                cv.value = {"label": "In Progress", "color": "#fdab3d"}
                cv.text = "In Progress"
                break
        
        item.updated_at = datetime.now()
    
    def _get_observation(self) -> np.ndarray:
        """Get current observation vector."""
        if not self.current_scenario:
            return np.zeros(self.observation_space.shape[0], dtype=np.float32)
        
        return self.state_processor.process_state(
            scenario=self.current_scenario,
            pending_tasks=self.pending_tasks,
            current_step=self.current_step,
            max_steps=self.max_steps
        )
    
    def _get_info(self) -> Dict:
        """Get additional info about current state."""
        info = {
            "step": self.current_step,
            "max_steps": self.max_steps,
            "pending_tasks": len(self.pending_tasks),
            "curriculum_level": self.curriculum_level,
            "episode_metrics": self.episode_metrics.copy()
        }
        
        if self.pending_tasks:
            current_task = self.pending_tasks[0]
            info["current_task"] = {
                "name": current_task["item"].name,
                "complexity": current_task["item"].complexity_score,
                "dependencies": len(current_task["item"].dependencies)
            }
        
        return info
    
    def _get_current_workloads(self) -> Dict[int, float]:
        """Calculate current workload for each user."""
        workloads = {}
        users = self.current_scenario["users"]
        
        for user in users:
            total_complexity = 0.0
            
            # Sum complexity of assigned tasks
            for board in self.current_scenario["boards"]:
                for group in board.groups:
                    for item in group.items:
                        for cv in item.column_values:
                            if (cv.id == "people" and 
                                isinstance(cv.value, dict) and 
                                cv.value.get("personsAndTeams")):
                                person_data = cv.value["personsAndTeams"][0]
                                if person_data.get("id") == user.id:
                                    total_complexity += item.complexity_score
            
            workloads[user.id] = total_complexity
        
        return workloads
    
    def _get_team_capacity(self) -> Dict[int, float]:
        """Get team capacity mapping."""
        capacity = {}
        for user in self.current_scenario["users"]:
            capacity[user.id] = user.capacity_hours
        return capacity
    
    def _get_item_status(self, item) -> str:
        """Get current status of an item."""
        for cv in item.column_values:
            if cv.id == "status":
                return cv.text or "New"
        return "New"
    
    def _calculate_final_metrics(self):
        """Calculate final episode metrics."""
        workloads = self._get_current_workloads()
        capacities = self._get_team_capacity()
        
        # Calculate workload balance (lower variance is better)
        utilization_rates = [
            workloads.get(user_id, 0) / capacity 
            for user_id, capacity in capacities.items()
        ]
        self.episode_metrics["workload_balance_score"] = 1.0 - np.var(utilization_rates)
        
        # Calculate average reward per action
        if self.completed_actions:
            self.episode_metrics["avg_reward_per_action"] = (
                self.episode_metrics["total_reward"] / len(self.completed_actions)
            )
        
        # Calculate completion rate
        total_tasks = len(self.completed_actions) + len(self.pending_tasks)
        self.episode_metrics["completion_rate"] = len(self.completed_actions) / total_tasks if total_tasks > 0 else 0
    
    def render(self, mode: str = "human") -> Optional[np.ndarray]:
        """Render the environment state."""
        if mode == "human":
            print(f"\n=== Monday.com RL Environment - Step {self.current_step}/{self.max_steps} ===")
            print(f"Curriculum Level: {self.curriculum_level}")
            print(f"Pending Tasks: {len(self.pending_tasks)}")
            print(f"Completed Actions: {len(self.completed_actions)}")
            print(f"Total Reward: {self.episode_metrics.get('total_reward', 0):.2f}")
            
            if self.pending_tasks:
                current_task = self.pending_tasks[0]
                print(f"\nCurrent Task: {current_task['item'].name}")
                print(f"Complexity: {current_task['item'].complexity_score:.1f}")
                print(f"Dependencies: {len(current_task['item'].dependencies)}")
            
            # Show team workloads
            workloads = self._get_current_workloads()
            capacities = self._get_team_capacity()
            print(f"\nTeam Workloads:")
            for user in self.current_scenario["users"]:
                utilization = workloads.get(user.id, 0) / capacities[user.id]
                print(f"  {user.name}: {utilization:.1%} ({workloads.get(user.id, 0):.1f}/{capacities[user.id]:.1f})")
            
            print("=" * 60)
        
        return None
    
    def close(self):
        """Clean up environment resources."""
        pass
    
    def get_action_meanings(self) -> List[str]:
        """Get human-readable action meanings."""
        return [
            "Assignee ID (0 to num_users-1)",
            "Deadline Offset (0 to 30 days)",
            "Priority Level (0=Low, 1=Medium, 2=High, 3=Critical)"
        ]
    
    def set_curriculum_level(self, level: int):
        """Update curriculum difficulty level."""
        self.curriculum_level = max(1, min(level, 10))
        logger.info(f"Updated curriculum level to {self.curriculum_level}")
