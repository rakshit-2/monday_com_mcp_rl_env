"""
Simple Monday.com MCP Server
7 basic tools for natural exploration by Claude/GPT.
"""

import os
import sys
import json
import logging
from typing import Dict, List, Any

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from .monday_mcp_tools import MondayMCPTools

class CompleteMondayMCPServer:
    """Simple Monday.com MCP Server with 7 basic tools for exploration."""
    
    def __init__(self, api_token: str = None):
        self.api_token = api_token or os.getenv('MONDAY_TOKEN', 'simulation_token')
        self.tools = MondayMCPTools(api_token=self.api_token)
        self.available_tools = self._get_basic_tools()
        logger.info(f"Initialized Simple Monday MCP Server with {len(self.available_tools)} tools")
    
    def _get_basic_tools(self) -> Dict[str, Dict[str, Any]]:
        """Get 7 basic Monday.com tools for natural exploration."""
        return {
            "create_task": {
                "name": "create_task",
                "description": "Create a new task on a Monday.com board",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "board_id": {"type": "string", "description": "Board ID to create task on"},
                        "task_name": {"type": "string", "description": "Name of the task"},
                        "description": {"type": "string", "description": "Task description (optional)"}
                    },
                    "required": ["board_id", "task_name"]
                },
                "handler": self.tools.create_item
            },
            
            "list_boards": {
                "name": "list_boards", 
                "description": "List all available Monday.com boards",
                "inputSchema": {"type": "object", "properties": {}},
                "handler": self.tools.list_boards
            },
            
            "get_board_tasks": {
                "name": "get_board_tasks",
                "description": "Get all tasks from a specific board",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "board_id": {"type": "string", "description": "ID of the board"}
                    },
                    "required": ["board_id"]
                },
                "handler": self.tools.get_board_schema
            },
            
            "update_task": {
                "name": "update_task",
                "description": "Update properties of an existing task",
                "inputSchema": {
                    "type": "object", 
                    "properties": {
                        "task_id": {"type": "string", "description": "ID of task to update"},
                        "property": {"type": "string", "description": "Property to update (status, priority, etc.)"},
                        "value": {"type": "string", "description": "New value"}
                    },
                    "required": ["task_id", "property", "value"]
                },
                "handler": self.tools.change_item_column_values
            },
            
            "assign_task": {
                "name": "assign_task",
                "description": "Assign a task to a team member",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "task_id": {"type": "string", "description": "ID of task to assign"},
                        "user_id": {"type": "string", "description": "ID of user to assign to"}
                    },
                    "required": ["task_id", "user_id"]
                },
                "handler": self.tools.change_item_column_values
            },
            
            "create_board": {
                "name": "create_board",
                "description": "Create a new project board",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "board_name": {"type": "string", "description": "Name of the new board"}
                    },
                    "required": ["board_name"]
                },
                "handler": self.tools.create_board
            },
            
            "get_team_members": {
                "name": "get_team_members",
                "description": "List all team members and users",
                "inputSchema": {"type": "object", "properties": {}},
                "handler": self.tools.list_users_and_teams
            }
        }
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """List all available tools."""
        return [
            {
                "name": tool_def["name"],
                "description": tool_def["description"],
                "inputSchema": tool_def["inputSchema"]
            }
            for tool_def in self.available_tools.values()
        ]
    
    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a specific tool with arguments."""
        if name not in self.available_tools:
            raise ValueError(f"Tool '{name}' not found. Available tools: {list(self.available_tools.keys())}")
        
        tool_def = self.available_tools[name]
        handler = tool_def["handler"]
        
        try:
            logger.info(f"Calling tool '{name}' with arguments: {arguments}")
            result = handler(**arguments)
            logger.info(f"Tool '{name}' completed successfully")
            return {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(result, indent=2, default=str)
                    }
                ]
            }
        except Exception as e:
            logger.error(f"Error calling tool '{name}': {e}")
            return {
                "content": [
                    {
                        "type": "text", 
                        "text": f"Error: {str(e)}"
                    }
                ],
                "isError": True
            }
    
    def get_server_info(self) -> Dict[str, Any]:
        """Get server information."""
        return {
            "name": "Simple Monday.com MCP Server",
            "version": "1.0.0", 
            "description": "7 basic Monday.com tools for natural exploration",
            "total_tools": len(self.available_tools),
            "tools": list(self.available_tools.keys())
        }


def main():
    """Main entry point for the MCP server."""
    server = CompleteMondayMCPServer()
    
    # Print server info
    info = server.get_server_info()
    print(json.dumps(info, indent=2))
    
    # List available tools
    tools = server.list_tools()
    print(f"\nAvailable tools ({len(tools)}):")
    for tool in tools:
        print(f"  - {tool['name']}: {tool['description']}")
    
    logger.info("Simple Monday.com MCP Server started successfully")


if __name__ == "__main__":
    main()
