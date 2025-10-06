# Claude MCP Testing - Quick Guide

## 🚀 Start Server
```bash
python start_mcp_server.py
# Server will run continuously and wait for Claude connections
# Press Ctrl+C to stop
```

## 🤖 Test Claude Commands
- `"List all Monday.com boards"`
- `"Create a task called 'Fix bug' on board_001"`
- `"Show me team members"`
- `"Create a board called 'Q4 Planning'"`

## 🎯 Goal-Based Rewards
- **Goal achieved exactly** = 100 points
- **Goal not achieved** = 0 points

## 📊 Test Results
```bash
python test_claude_goals.py
```

## 🛠️ Available Tools (7)
1. `create_task` - Create task on board
2. `list_boards` - List all boards  
3. `get_board_tasks` - Get tasks from board
4. `update_task` - Update task properties
5. `assign_task` - Assign task to user
6. `create_board` - Create new board
7. `get_team_members` - List team members

## 📋 Sample Data
- 5 boards (board_001 to board_005)
- 12 team members
- Realistic project structure

That's it! Claude explores naturally, gets rewarded for exact goal achievement.
