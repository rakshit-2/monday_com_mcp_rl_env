"""
MCP server for Monday.com RL optimization tools.
"""

import os
import json
import logging
import sys
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

# Setup detailed logging
import os

# Try to create logs directory, but don't fail if we can't
try:
    os.makedirs('logs', exist_ok=True)
    log_handlers = [
        logging.FileHandler('logs/mcp_server.log'),
        logging.StreamHandler(sys.stderr)
    ]
except (OSError, PermissionError):
    # If we can't create log file, just use stderr
    log_handlers = [logging.StreamHandler(sys.stderr)]

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=log_handlers
)

logger = logging.getLogger(__name__)

# Simple MCP server implementation without external dependencies
class SimpleMCPServer:
    def __init__(self, name: str):
        self.name = name
        self.tools = {}
    
    def tool(self):
        def decorator(func):
            self.tools[func.__name__] = func
            return func
        return decorator
    
    def run(self):
        logger.info(f"Starting {self.name}")
        print(f"MCP Server '{self.name}' is running with {len(self.tools)} tools")
        # In a real MCP server, this would handle the MCP protocol
        # For now, we'll just make the tools available for direct import

# Initialize MCP server
mcp = SimpleMCPServer("Monday.com RL Task Optimizer")

# Global variables for model and trainer
_model = None
_trainer = None
_feedback_log = "logs/rl_feedback.json"


def _load_model():
    """Load the trained RL model."""
    global _model, _trainer
    
    if _model is None:
        try:
            from stable_baselines3 import PPO
            from ..training import MondayRLTrainer
            
            model_path = os.getenv('RL_MODEL_PATH', 'models/monday_rl_model')
            
            if os.path.exists(f"{model_path}.zip"):
                _trainer = MondayRLTrainer()
                _trainer.load_model(model_path)
                _model = _trainer.model
                logger.info(f"Loaded RL model from {model_path}")
            else:
                logger.warning(f"RL model not found at {model_path}. Using fallback behavior.")
        except Exception as e:
            logger.error(f"Error loading RL model: {e}")
    
    return _model


def _log_feedback(episode_data: Dict[str, Any]):
    """Log episode data for continuous learning."""
    try:
        # Try to create directory and log file
        os.makedirs(os.path.dirname(_feedback_log), exist_ok=True)
        
        with open(_feedback_log, 'a') as f:
            f.write(json.dumps(episode_data) + '\n')
        
        logger.info("Logged episode feedback for continuous learning")
    except (OSError, PermissionError) as e:
        # If we can't write to file system, just log to stderr
        logger.warning(f"Cannot write feedback to file (read-only filesystem): {e}")
        logger.info(f"Episode feedback: {json.dumps(episode_data)}")
    except Exception as e:
        logger.error(f"Error logging feedback: {e}")


def _fallback_task_assignment(tasks: List[Dict], team_members: List[Dict]) -> List[Dict]:
    """Fallback rule-based task assignment when RL model is not available."""
    assignments = []
    
    # Simple round-robin assignment with skill matching
    for i, task in enumerate(tasks):
        # Find best match based on skills
        best_assignee = team_members[i % len(team_members)]
        task_skills = task.get('required_skills', [])
        
        if task_skills:
            best_score = 0
            for member in team_members:
                member_skills = member.get('skills', [])
                match_score = len(set(task_skills) & set(member_skills))
                if match_score > best_score:
                    best_score = match_score
                    best_assignee = member
        
        # Estimate deadline based on complexity
        complexity = task.get('complexity', 1.0)
        capacity = best_assignee.get('capacity_hours', 8)
        estimated_days = max(1, int(complexity / (capacity / 8.0)))
        deadline = (datetime.now() + timedelta(days=estimated_days)).date().isoformat()
        
        assignment = {
            "task_id": task.get("id", f"task_{i}"),
            "task_name": task["name"],
            "assignee_id": best_assignee["id"],
            "assignee_name": best_assignee["name"],
            "recommended_deadline": deadline,
            "recommended_priority": task.get("priority", "Medium"),
            "complexity_score": complexity,
            "predicted_reward": 5.0,  # Neutral score
            "confidence_score": 0.6,  # Medium confidence for rule-based
            "method": "rule_based_fallback"
        }
        assignments.append(assignment)
    
    return assignments


@mcp.tool()
def optimize_task_assignments(
    tasks: List[Dict[str, Any]],
    team_members: List[Dict[str, Any]],
    board_context: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """
    Use RL to optimize task assignments for maximum team productivity.
    
    Args:
        tasks: List of tasks with properties like name, complexity, priority, dependencies
        team_members: List of team members with skills, capacity, current workload
        board_context: Optional context about the board and current state
    
    Returns:
        List of optimized task assignments with assignee, deadline, and predicted metrics
    """
    logger.info(f"🔧 optimize_task_assignments called with {len(tasks)} tasks and {len(team_members)} team members")
    try:
        model = _load_model()
        
        if model is None:
            # Fallback to rule-based assignment
            return _fallback_task_assignment(tasks, team_members)
        
        # Create temporary environment for optimization
        from ..rl_environment import MondayEnv
        env = MondayEnv(simulate=True, max_steps=len(tasks))
        
        # Run RL optimization
        obs, _ = env.reset()
        assignments = []
        total_reward = 0
        
        for i, task in enumerate(tasks):
            if i >= len(tasks):
                break
            
            # Get RL action
            action, _ = model.predict(obs, deterministic=True)
            assignee_id, deadline_offset, priority_level = action
            
            # Execute action
            obs, reward, terminated, truncated, info = env.step(action)
            total_reward += reward
            
            # Convert to output format
            if assignee_id < len(team_members):
                assignee = team_members[assignee_id]
                deadline = (datetime.now() + timedelta(days=int(deadline_offset))).date().isoformat()
                
                priority_map = ["Low", "Medium", "High", "Critical"]
                priority = priority_map[min(priority_level, 3)]
                
                assignment = {
                    "task_id": task.get("id", f"task_{i}"),
                    "task_name": task["name"],
                    "assignee_id": assignee["id"],
                    "assignee_name": assignee["name"],
                    "recommended_deadline": deadline,
                    "recommended_priority": priority,
                    "complexity_score": task.get("complexity", 1.0),
                    "predicted_reward": float(reward),
                    "confidence_score": min(1.0, abs(reward) / 10.0),
                    "method": "rl_optimized"
                }
                assignments.append(assignment)
        
        # Log episode for continuous learning
        episode_data = {
            "timestamp": datetime.now().isoformat(),
            "num_tasks": len(tasks),
            "num_team_members": len(team_members),
            "assignments": assignments,
            "total_reward": float(total_reward),
            "board_context": board_context
        }
        _log_feedback(episode_data)
        
        env.close()
        return assignments
        
    except Exception as e:
        logger.error(f"Error in optimize_task_assignments: {e}")
        return _fallback_task_assignment(tasks, team_members)


@mcp.tool()
def predict_completion_times(
    tasks: List[Dict[str, Any]],
    assignees: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Predict realistic completion times for tasks based on complexity and assignee capacity.
    
    Args:
        tasks: List of tasks with complexity and requirements
        assignees: List of assignees with skills and capacity
    
    Returns:
        List of completion time predictions with confidence intervals
    """
    logger.info(f"⏱️  predict_completion_times called with {len(tasks)} tasks and {len(assignees)} assignees")
    predictions = []
    
    for task in tasks:
        complexity = task.get("complexity", 1.0)
        assignee_id = task.get("assignee_id")
        
        # Find assignee
        assignee = None
        for a in assignees:
            if a.get("id") == assignee_id:
                assignee = a
                break
        
        if assignee is None:
            # Use average team capacity
            avg_capacity = sum(a.get("capacity_hours", 8) for a in assignees) / len(assignees)
            estimated_days = complexity / (avg_capacity / 8.0)
        else:
            capacity = assignee.get("capacity_hours", 8)
            # Simple skill match calculation
            task_skills = set(task.get("required_skills", []))
            assignee_skills = set(assignee.get("skills", []))
            skill_match = len(task_skills & assignee_skills) / max(len(task_skills), 1)
            
            # Adjust for skill match (better match = faster completion)
            efficiency_factor = 0.7 + (skill_match * 0.6)  # 0.7 to 1.3 range
            estimated_days = complexity / (capacity / 8.0) / efficiency_factor
        
        # Add some uncertainty
        min_days = max(1, int(estimated_days * 0.8))
        max_days = int(estimated_days * 1.4)
        
        prediction = {
            "task_id": task.get("id", "unknown"),
            "task_name": task["name"],
            "estimated_days": int(estimated_days),
            "min_days": min_days,
            "max_days": max_days,
            "confidence": 0.8 if assignee else 0.6,
            "factors": {
                "complexity": complexity,
                "assignee_capacity": assignee.get("capacity_hours", 8) if assignee else avg_capacity,
                "skill_match": skill_match if assignee else 0.5
            }
        }
        predictions.append(prediction)
    
    return predictions


@mcp.tool()
def analyze_board_efficiency(
    board_data: Dict[str, Any],
    historical_data: Optional[List[Dict]] = None
) -> Dict[str, Any]:
    """
    Analyze board efficiency and provide optimization recommendations.
    
    Args:
        board_data: Current board state with items, groups, and assignments
        historical_data: Optional historical performance data
    
    Returns:
        Analysis results with efficiency metrics and recommendations
    """
    logger.info(f"📊 analyze_board_efficiency called with board '{board_data.get('id', 'unknown')}' containing {len(board_data.get('items', []))} items")
    try:
        items = board_data.get("items", [])
        groups = board_data.get("groups", [])
        
        # Calculate basic metrics
        total_items = len(items)
        completed_items = len([item for item in items if item.get("status") == "Done"])
        in_progress_items = len([item for item in items if item.get("status") == "In Progress"])
        overdue_items = len([item for item in items if _is_overdue(item)])
        
        completion_rate = completed_items / max(total_items, 1)
        
        # Workload distribution analysis
        assignee_workloads = {}
        for item in items:
            assignee_id = item.get("assignee_id")
            if assignee_id:
                complexity = item.get("complexity", 1.0)
                assignee_workloads[assignee_id] = assignee_workloads.get(assignee_id, 0) + complexity
        
        workload_variance = 0
        if len(assignee_workloads) > 1:
            workloads = list(assignee_workloads.values())
            mean_workload = sum(workloads) / len(workloads)
            workload_variance = sum((w - mean_workload) ** 2 for w in workloads) / len(workloads)
        
        # Generate recommendations
        recommendations = []
        
        if completion_rate < 0.7:
            recommendations.append({
                "type": "completion_rate",
                "message": "Low completion rate detected. Consider reviewing task complexity and deadlines.",
                "priority": "high"
            })
        
        if overdue_items > total_items * 0.2:
            recommendations.append({
                "type": "overdue_tasks",
                "message": f"{overdue_items} tasks are overdue. Review deadline setting process.",
                "priority": "high"
            })
        
        if workload_variance > 5.0:
            recommendations.append({
                "type": "workload_balance",
                "message": "Uneven workload distribution detected. Consider rebalancing assignments.",
                "priority": "medium"
            })
        
        analysis = {
            "board_id": board_data.get("id", "unknown"),
            "analysis_timestamp": datetime.now().isoformat(),
            "metrics": {
                "total_items": total_items,
                "completion_rate": completion_rate,
                "overdue_rate": overdue_items / max(total_items, 1),
                "in_progress_rate": in_progress_items / max(total_items, 1),
                "workload_variance": workload_variance,
                "efficiency_score": _calculate_efficiency_score(completion_rate, overdue_items / max(total_items, 1), workload_variance)
            },
            "workload_distribution": assignee_workloads,
            "recommendations": recommendations,
            "status": "healthy" if len([r for r in recommendations if r["priority"] == "high"]) == 0 else "needs_attention"
        }
        
        return analysis
        
    except Exception as e:
        logger.error(f"Error in analyze_board_efficiency: {e}")
        return {"error": str(e), "status": "error"}


def _is_overdue(item: Dict) -> bool:
    """Check if an item is overdue."""
    due_date_str = item.get("due_date")
    if not due_date_str:
        return False
    
    try:
        due_date = datetime.fromisoformat(due_date_str.replace('Z', '+00:00')).date()
        return due_date < datetime.now().date() and item.get("status") != "Done"
    except:
        return False


def _calculate_efficiency_score(completion_rate: float, overdue_rate: float, workload_variance: float) -> float:
    """Calculate overall efficiency score (0-100)."""
    # Weighted combination of factors
    completion_score = completion_rate * 40  # 40% weight
    overdue_penalty = (1 - overdue_rate) * 30  # 30% weight
    balance_score = max(0, (10 - workload_variance) / 10) * 30  # 30% weight
    
    return min(100, max(0, completion_score + overdue_penalty + balance_score))


if __name__ == "__main__":
    mcp.run()
