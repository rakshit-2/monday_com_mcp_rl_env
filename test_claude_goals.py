#!/usr/bin/env python3
"""
Simple Goal-Based Testing for Claude MCP Integration
Sets specific goals, lets Claude attempt them via MCP, rewards based on exact goal achievement.
"""

import json
import sys
import os
from datetime import datetime
from typing import Dict, Any, Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
from src.mcp_server.complete_monday_server import CompleteMondayMCPServer

class ClaudeGoalTester:
    """Simple goal-based testing system for Claude's MCP interactions."""
    
    def __init__(self):
        self.server = CompleteMondayMCPServer()
        self.current_goal = None
        self.session_log = []
        
    def set_goal(self, goal_description: str, expected_result: Dict[str, Any]):
        """Set a specific goal for Claude to achieve."""
        self.current_goal = {
            "description": goal_description,
            "expected_result": expected_result,
            "start_time": datetime.now().isoformat(),
            "status": "active"
        }
        print(f"🎯 GOAL SET: {goal_description}")
        print(f"📋 Expected Result: {json.dumps(expected_result, indent=2)}")
        return self.current_goal
    
    def check_goal_achievement(self, claude_result: Dict[str, Any]) -> Dict[str, Any]:
        """Check if Claude achieved the current goal exactly."""
        if not self.current_goal:
            return {"error": "No active goal set"}
        
        goal_achieved = self._compare_results(self.current_goal["expected_result"], claude_result)
        
        result = {
            "goal": self.current_goal["description"],
            "achieved": goal_achieved,
            "reward": 100 if goal_achieved else 0,
            "claude_result": claude_result,
            "expected_result": self.current_goal["expected_result"],
            "timestamp": datetime.now().isoformat()
        }
        
        # Log the result
        self.session_log.append(result)
        
        # Print feedback
        if goal_achieved:
            print("✅ GOAL ACHIEVED! +100 points")
            print("🎉 Claude successfully completed the task exactly as expected!")
        else:
            print("❌ GOAL NOT ACHIEVED! 0 points")
            print("💡 Claude's result didn't match the expected outcome.")
        
        # Reset goal
        self.current_goal = None
        
        return result
    
    def _compare_results(self, expected: Dict[str, Any], actual: Dict[str, Any]) -> bool:
        """Compare expected vs actual results for exact match."""
        # Simple comparison - can be made more sophisticated
        if "task_created" in expected:
            return (
                actual.get("task_created") == expected["task_created"] and
                actual.get("task_name") == expected.get("task_name") and
                actual.get("board_id") == expected.get("board_id")
            )
        elif "board_created" in expected:
            return (
                actual.get("board_created") == expected["board_created"] and
                actual.get("board_name") == expected.get("board_name")
            )
        elif "boards_listed" in expected:
            return actual.get("boards_listed") == expected["boards_listed"]
        elif "team_members_listed" in expected:
            return actual.get("team_members_listed") == expected["team_members_listed"]
        
        return False
    
    def get_session_summary(self) -> Dict[str, Any]:
        """Get summary of the testing session."""
        total_goals = len(self.session_log)
        achieved_goals = sum(1 for result in self.session_log if result["achieved"])
        total_score = sum(result["reward"] for result in self.session_log)
        
        return {
            "total_goals": total_goals,
            "achieved_goals": achieved_goals,
            "success_rate": (achieved_goals / total_goals * 100) if total_goals > 0 else 0,
            "total_score": total_score,
            "average_score": total_score / total_goals if total_goals > 0 else 0,
            "session_log": self.session_log
        }
    
    def print_session_summary(self):
        """Print a formatted session summary."""
        summary = self.get_session_summary()
        
        print("\n" + "="*60)
        print("📊 CLAUDE TESTING SESSION SUMMARY")
        print("="*60)
        print(f"🎯 Total Goals: {summary['total_goals']}")
        print(f"✅ Goals Achieved: {summary['achieved_goals']}")
        print(f"📈 Success Rate: {summary['success_rate']:.1f}%")
        print(f"🏆 Total Score: {summary['total_score']} points")
        print(f"📊 Average Score: {summary['average_score']:.1f} points per goal")
        
        if summary['session_log']:
            print("\n📋 Goal Results:")
            for i, result in enumerate(summary['session_log'], 1):
                status = "✅" if result['achieved'] else "❌"
                print(f"  {i}. {status} {result['goal']} ({result['reward']} points)")
        
        print("="*60)

# Predefined test goals for Claude
def get_test_goals():
    """Get a list of test goals for Claude to attempt."""
    return [
        {
            "description": "List all Monday.com boards",
            "expected_result": {
                "boards_listed": True,
                "board_count": 5
            }
        },
        {
            "description": "Create a task called 'Fix homepage bug' on board_001",
            "expected_result": {
                "task_created": True,
                "task_name": "Fix homepage bug",
                "board_id": "board_001"
            }
        },
        {
            "description": "List all team members",
            "expected_result": {
                "team_members_listed": True,
                "member_count": 12
            }
        },
        {
            "description": "Create a new board called 'Q4 Planning'",
            "expected_result": {
                "board_created": True,
                "board_name": "Q4 Planning"
            }
        }
    ]

def main():
    """Main function to demonstrate the goal testing system."""
    print("🧪 Claude Goal-Based Testing System")
    print("="*50)
    
    tester = ClaudeGoalTester()
    test_goals = get_test_goals()
    
    print(f"📋 Available test goals: {len(test_goals)}")
    print("\n🎯 Example Goals for Claude:")
    for i, goal in enumerate(test_goals, 1):
        print(f"  {i}. {goal['description']}")
    
    print("\n" + "="*50)
    print("🤖 HOW TO USE WITH CLAUDE:")
    print("="*50)
    print("1. Start the MCP server: python start_mcp_server.py")
    print("2. In Claude, try these commands:")
    print("   - 'List all the Monday.com boards'")
    print("   - 'Create a task called \"Fix homepage bug\" on board_001'")
    print("   - 'Show me all team members'")
    print("   - 'Create a new board called \"Q4 Planning\"'")
    print("3. Check if Claude's results match the expected outcomes")
    print("4. Award points based on exact goal achievement")
    
    print("\n💡 Goal Achievement Criteria:")
    print("- ✅ Exact match = 100 points")
    print("- ❌ No match = 0 points")
    print("- Simple binary reward system")
    
    # Example of setting and checking a goal
    print("\n🔬 Example Goal Test:")
    goal = tester.set_goal(
        "List all Monday.com boards",
        {"boards_listed": True, "board_count": 5}
    )
    
    # Simulate Claude's result
    claude_result = {"boards_listed": True, "board_count": 5}
    result = tester.check_goal_achievement(claude_result)
    
    tester.print_session_summary()

if __name__ == "__main__":
    main()
