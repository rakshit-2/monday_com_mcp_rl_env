# 🤖 Connect Monday.com RL Optimizer to Claude Desktop

This guide shows how to connect the Monday.com RL Task Optimizer to Claude Desktop so Claude can use the RL-powered tools to optimize task management.

## 🚀 Quick Setup

### 1. Install Dependencies

```bash
cd /Users/apple/Desktop/scaler_ai/rl_env/monday_com
pip install -r requirements.txt
```

### 2. Configure Claude Desktop

**Option A: Copy the provided config**
Copy the contents of `mcp_config.json` to your Claude Desktop configuration file:

**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows:** `%APPDATA%/Claude/claude_desktop_config.json`

**Option B: Manual configuration**
Add this to your Claude Desktop MCP configuration:

```json
{
  "mcpServers": {
    "monday-rl-optimizer": {
      "command": "python",
      "args": ["-m", "src.mcp_server.server"],
      "cwd": "/Users/apple/Desktop/scaler_ai/rl_env/monday_com",
      "env": {
        "MONDAY_API_TOKEN": "${MONDAY_API_TOKEN}",
        "RL_MODEL_PATH": "models/monday_rl_model",
        "SIMULATION_MODE": "true",
        "LOG_LEVEL": "INFO"
      }
    }
  }
}
```

### 3. Set Environment Variables (Optional)

If you want to use real Monday.com API:

```bash
export MONDAY_API_TOKEN="your_monday_api_token_here"
```

### 4. Restart Claude Desktop

Close and reopen Claude Desktop to load the new MCP server.

## 🎯 Available Tools for Claude

Once connected, Claude will have access to these RL-powered tools:

### 1. `optimize_task_assignments`

**Purpose:** Intelligently assign tasks to team members for maximum productivity

**Example usage in Claude:**

```
I have these tasks:
- Fix login bug (complexity: 3, priority: High, skills: backend)
- Design new UI (complexity: 5, priority: Medium, skills: design, frontend)

And these team members:
- Alice (skills: backend, python, capacity: 8 hours)
- Bob (skills: frontend, design, capacity: 6 hours)

Please optimize the task assignments.
```

### 2. `predict_completion_times`

**Purpose:** Predict realistic completion times with confidence intervals

**Example usage in Claude:**

```
Can you predict completion times for these assigned tasks?
- Task 1: Fix login bug (assigned to Alice, complexity: 3)
- Task 2: Design UI (assigned to Bob, complexity: 5)
```

### 3. `analyze_board_efficiency`

**Purpose:** Analyze board performance and provide optimization recommendations

**Example usage in Claude:**

```
Please analyze the efficiency of this Monday.com board:
- 10 total items
- 6 completed, 3 in progress, 1 new
- Workload: Alice (15 points), Bob (8 points), Carol (12 points)
```

## 🧪 Test the Connection

After setup, test in Claude Desktop:

```
Hi Claude! Can you help me optimize task assignments using the Monday.com RL optimizer? I have 2 tasks and 2 team members to assign them to.
```

Claude should respond with access to the RL optimization tools!

## 🔧 Troubleshooting

### MCP Server Not Starting

1. Check Python path: `which python`
2. Verify dependencies: `pip list | grep -E "(mcp|stable-baselines3|gymnasium)"`
3. Test manually: `python -m src.mcp_server.server`

### Tools Not Available in Claude

1. Restart Claude Desktop completely
2. Check MCP configuration file syntax
3. Verify file paths in configuration

### Permission Issues

```bash
chmod +x src/mcp_server/server.py
```

## 🎯 Example Claude Conversations

### Task Assignment Optimization

**You:** "I need to assign these development tasks optimally. I have a login bug fix (complexity 3, needs backend skills) and a UI redesign (complexity 5, needs design skills). My team: Alice (backend expert, 8h capacity) and Bob (design expert, 6h capacity)."

**Claude:** _Uses optimize_task_assignments tool_ "Based on the RL optimization, I recommend assigning the login bug fix to Alice and the UI redesign to Bob. The system predicts this will achieve optimal workload balance and skill matching..."

### Board Analysis

**You:** "Can you analyze my Monday.com board efficiency? I have 15 items total: 8 done, 4 in progress, 2 new, 1 overdue."

**Claude:** _Uses analyze_board_efficiency tool_ "Your board shows a 53% completion rate with some efficiency concerns. The RL system recommends focusing on the overdue item and rebalancing workloads..."

## 🚀 Advanced Usage

### Real Monday.com Integration

To connect to real Monday.com boards:

1. Get API token from Monday.com
2. Set `SIMULATION_MODE=false` in config
3. Add your board IDs to requests

### Custom Training

Train the RL model on your specific data:

```bash
python train_model.py
```

The trained model will automatically be used by Claude for better optimization!

## 📊 What Claude Can Do

With this setup, Claude can:

- ✅ Optimize task assignments using RL
- ✅ Predict realistic completion times
- ✅ Analyze board efficiency
- ✅ Provide data-driven recommendations
- ✅ Learn from your team's patterns
- ✅ Balance workloads intelligently
- ✅ Match tasks to skills optimally

**Claude now has AI-powered project management superpowers! 🎉**
