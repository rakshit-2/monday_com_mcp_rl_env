#!/usr/bin/env python3
"""
Start the Simple Monday.com MCP Server for Claude to use.
This runs the server that Claude will connect to via MCP protocol.
"""

import subprocess
import sys
import os
import time

def start_mcp_server():
    """Start the MCP server for Claude to connect to."""
    print("🚀 Starting Simple Monday.com MCP Server for Claude...")
    print("=" * 60)
    
    # Change to project directory
    project_dir = "/Users/apple/Desktop/scaler_ai/rl_env/monday_com"
    os.chdir(project_dir)
    
    print(f"📁 Working directory: {project_dir}")
    print("🔧 Server configuration:")
    print("   - 7 basic Monday.com tools")
    print("   - Natural exploration mode")
    print("   - Simulation data (5 boards, 12 users)")
    
    print("\n🎯 Available tools for Claude:")
    tools = [
        "create_task - Create a new task on a Monday.com board",
        "list_boards - List all available Monday.com boards", 
        "get_board_tasks - Get all tasks from a specific board",
        "update_task - Update properties of an existing task",
        "assign_task - Assign a task to a team member",
        "create_board - Create a new project board",
        "get_team_members - List all team members and users"
    ]
    
    for tool in tools:
        print(f"   - {tool}")
    
    print("\n" + "=" * 60)
    print("🤖 Claude can now use these commands:")
    print('   "List all the Monday.com boards"')
    print('   "Create a task called \'Fix homepage\' on board board_001"')
    print('   "Show me the team members"')
    print('   "Create a new board called \'Q4 Planning\'"')
    print("=" * 60)
    
    print("\n⚡ Starting MCP server...")
    
    try:
        # Start the MCP protocol server (not the demo server)
        cmd = [sys.executable, "-m", "src.mcp_server.mcp_protocol_server"]
        process = subprocess.Popen(
            cmd,
            cwd=project_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        # Give it a moment to start
        time.sleep(2)
        
        if process.poll() is None:
            print("✅ MCP Server is running!")
            print("\n📋 Next steps:")
            print("1. Make sure Claude is configured with the MCP server")
            print("2. In Claude, try: 'List all Monday.com boards'")
            print("3. Watch the server logs below for Claude's actions")
            print("\n🔍 Server logs:")
            print("-" * 40)
            
            # Stream output
            try:
                while True:
                    output = process.stdout.readline()
                    if output:
                        print(output.strip())
                    elif process.poll() is not None:
                        break
            except KeyboardInterrupt:
                print("\n🛑 Stopping MCP server...")
                process.terminate()
                process.wait()
                print("✅ Server stopped")
        else:
            print("❌ Failed to start MCP server")
            stdout, stderr = process.communicate()
            if stderr:
                print(f"Error: {stderr}")
                
    except Exception as e:
        print(f"❌ Error starting server: {e}")

if __name__ == "__main__":
    start_mcp_server()
