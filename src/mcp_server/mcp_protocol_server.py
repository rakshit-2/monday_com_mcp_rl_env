#!/usr/bin/env python3
"""
Simple MCP protocol server for Monday.com basic tools.
"""

import json
import sys
import logging
from typing import Dict, List, Any, Optional

# Import our simple Monday.com server
from .complete_monday_server import CompleteMondayMCPServer

# Setup logging to stderr so Claude Desktop can see it
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)

logger = logging.getLogger(__name__)


class MondayMCPServer:
    """MCP protocol compliant server with 7 simple Monday.com tools."""
    
    def __init__(self):
        self.monday_server = CompleteMondayMCPServer()
        self.tools = self.monday_server.available_tools
    
    def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle MCP requests."""
        try:
            method = request.get("method")
            params = request.get("params", {})
            request_id = request.get("id")
            
            logger.info(f"Handling request: {method}")
            
            if method == "initialize":
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "protocolVersion": "2025-06-18",
                        "capabilities": {
                            "tools": {}
                        },
                        "serverInfo": {
                            "name": "simple-monday",
                            "version": "1.0.0"
                        }
                    }
                }
            
            elif method == "tools/list":
                # Get clean tool definitions without handlers
                clean_tools = []
                for tool_def in self.tools.values():
                    clean_tool = {
                        "name": tool_def["name"],
                        "description": tool_def["description"],
                        "inputSchema": tool_def["inputSchema"]
                    }
                    clean_tools.append(clean_tool)
                
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "tools": clean_tools
                    }
                }
            
            elif method == "tools/call":
                tool_name = params.get("name")
                arguments = params.get("arguments", {})
                
                logger.info(f"Calling tool: {tool_name} with args: {arguments}")
                
                # Use the Monday.com server to call the tool
                try:
                    result = self.monday_server.call_tool(tool_name, arguments)
                    return {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "result": {
                            "content": [
                                {
                                    "type": "text",
                                    "text": json.dumps(result, indent=2)
                                }
                            ]
                        }
                    }
                except Exception as e:
                    logger.error(f"Tool call failed: {e}")
                    return {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "error": {
                            "code": -32603,
                            "message": f"Tool execution failed: {str(e)}"
                        }
                    }
            
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32601,
                        "message": f"Unknown method: {method}"
                    }
                }
        
        except Exception as e:
            logger.error(f"Error handling request: {e}")
            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "error": {
                    "code": -32603,
                    "message": f"Internal error: {str(e)}"
                }
            }
    
    def run(self):
        """Run the MCP server."""
        logger.info("Starting Simple Monday.com MCP Server")
        
        # Read from stdin and write to stdout (MCP protocol)
        try:
            for line in sys.stdin:
                if not line.strip():
                    continue
                
                try:
                    request = json.loads(line.strip())
                    response = self.handle_request(request)
                    print(json.dumps(response), flush=True)
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON received: {e}")
                    error_response = {
                        "jsonrpc": "2.0",
                        "id": None,
                        "error": {
                            "code": -32700,
                            "message": "Parse error"
                        }
                    }
                    print(json.dumps(error_response), flush=True)
                except Exception as e:
                    logger.error(f"Error processing request: {e}")
                    error_response = {
                        "jsonrpc": "2.0",
                        "id": None,
                        "error": {
                            "code": -32603,
                            "message": f"Internal error: {str(e)}"
                        }
                    }
                    print(json.dumps(error_response), flush=True)
        
        except KeyboardInterrupt:
            logger.info("Server stopped by user")
        except Exception as e:
            logger.error(f"Server error: {e}")


if __name__ == "__main__":
    server = MondayMCPServer()
    server.run()
