"""
Monday.com API wrapper with simulation support.
"""

import os
import json
import logging
from typing import List, Dict, Any, Optional, Union
from datetime import datetime, timedelta
import requests
from .contracts import (
    MondayAPIContracts, MondayWorkspace, MondayBoard, 
    MondayGroup, MondayItem, MondayUser, MondayColumnValue
)

logger = logging.getLogger(__name__)


class MondayWrapper:
    """
    Monday.com API wrapper that supports both real API calls and simulation mode.
    """
    
    def __init__(self, api_token: Optional[str] = None, simulate: bool = True):
        self.api_token = api_token or os.getenv('MONDAY_API_TOKEN')
        self.simulate = simulate
        self.api_url = "https://api.monday.com/v2"
        self.headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
            "API-Version": "2023-10"
        } if self.api_token else {}
        
        # Simulation data storage
        self.sim_workspaces: Dict[str, MondayWorkspace] = {}
        self.sim_boards: Dict[str, MondayBoard] = {}
        self.sim_users: Dict[int, MondayUser] = {}
        self.sim_item_counter = 1000
        
        if simulate:
            self._initialize_simulation_data()
    
    def _initialize_simulation_data(self):
        """Initialize simulation data with realistic structures."""
        # Create sample users
        sample_users = [
            MondayUser(id=1, name="Alice Johnson", email="alice@company.com", capacity_hours=8.0, skills=["frontend", "react"]),
            MondayUser(id=2, name="Bob Smith", email="bob@company.com", capacity_hours=6.0, skills=["backend", "python"]),
            MondayUser(id=3, name="Carol Davis", email="carol@company.com", capacity_hours=7.0, skills=["design", "ui/ux"]),
            MondayUser(id=4, name="David Wilson", email="david@company.com", capacity_hours=8.0, skills=["fullstack", "devops"]),
            MondayUser(id=5, name="Eve Brown", email="eve@company.com", capacity_hours=5.0, skills=["qa", "testing"])
        ]
        
        for user in sample_users:
            self.sim_users[user.id] = user
        
        # Create sample workspace
        workspace = MondayWorkspace(
            id="ws_001",
            name="Development Team",
            created_at=datetime.now() - timedelta(days=30),
            users=sample_users
        )
        self.sim_workspaces[workspace.id] = workspace
        
        # Create sample boards
        self._create_sample_boards(workspace.id)
    
    def _create_sample_boards(self, workspace_id: str):
        """Create sample boards with realistic data."""
        boards_data = [
            {
                "name": "Sprint Planning",
                "description": "Current sprint tasks and planning",
                "groups": [
                    {"title": "Backlog", "color": "#c4c4c4"},
                    {"title": "In Progress", "color": "#fdab3d"},
                    {"title": "Review", "color": "#00c875"},
                    {"title": "Done", "color": "#579bfc"}
                ]
            },
            {
                "name": "Bug Tracking",
                "description": "Bug reports and fixes",
                "groups": [
                    {"title": "New Bugs", "color": "#e2445c"},
                    {"title": "In Progress", "color": "#fdab3d"},
                    {"title": "Testing", "color": "#00c875"},
                    {"title": "Resolved", "color": "#579bfc"}
                ]
            }
        ]
        
        for i, board_data in enumerate(boards_data):
            board_id = f"board_{i+1:03d}"
            groups = []
            
            for j, group_data in enumerate(board_data["groups"]):
                group_id = f"group_{i+1}_{j+1}"
                group = MondayGroup(
                    id=group_id,
                    title=group_data["title"],
                    color=group_data["color"],
                    position=j
                )
                groups.append(group)
            
            board = MondayBoard(
                id=board_id,
                name=board_data["name"],
                description=board_data["description"],
                workspace_id=workspace_id,
                created_at=datetime.now() - timedelta(days=20),
                groups=groups,
                owners=[self.sim_users[1], self.sim_users[2]],
                subscribers=list(self.sim_users.values())
            )
            
            self.sim_boards[board_id] = board
    
    def _make_api_call(self, query: str, variables: Optional[Dict] = None) -> Dict[str, Any]:
        """Make a GraphQL API call to Monday.com."""
        if self.simulate:
            return self._simulate_api_call(query, variables)
        
        if not self.api_token:
            raise ValueError("API token required for real API calls")
        
        payload = {"query": query}
        if variables:
            payload["variables"] = variables
        
        try:
            response = requests.post(
                self.api_url,
                headers=self.headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"API call failed: {e}")
            raise
    
    def _simulate_api_call(self, query: str, variables: Optional[Dict] = None) -> Dict[str, Any]:
        """Simulate API call responses based on query type."""
        # Simple query parsing - in a real implementation, you'd use a GraphQL parser
        if "boards" in query.lower():
            return self._simulate_boards_query(variables)
        elif "users" in query.lower():
            return self._simulate_users_query()
        elif "workspaces" in query.lower():
            return self._simulate_workspaces_query()
        elif "create_item" in query.lower():
            return self._simulate_create_item(variables)
        elif "change_column_value" in query.lower():
            return self._simulate_update_column(variables)
        else:
            return {"data": {}, "errors": []}
    
    def _simulate_boards_query(self, variables: Optional[Dict] = None) -> Dict[str, Any]:
        """Simulate boards query response."""
        board_ids = variables.get("ids", []) if variables else []
        
        if board_ids:
            boards = [self.sim_boards[bid] for bid in board_ids if bid in self.sim_boards]
        else:
            boards = list(self.sim_boards.values())
        
        boards_data = []
        for board in boards:
            board_dict = board.dict()
            # Convert datetime objects to strings
            board_dict["created_at"] = board.created_at.isoformat()
            if board.updated_at:
                board_dict["updated_at"] = board.updated_at.isoformat()
            boards_data.append(board_dict)
        
        return {"data": {"boards": boards_data}}
    
    def _simulate_users_query(self) -> Dict[str, Any]:
        """Simulate users query response."""
        users_data = []
        for user in self.sim_users.values():
            user_dict = user.dict()
            user_dict["created_at"] = datetime.now().isoformat()
            user_dict["time_zone_identifier"] = user.timezone
            users_data.append(user_dict)
        
        return {"data": {"users": users_data}}
    
    def _simulate_workspaces_query(self) -> Dict[str, Any]:
        """Simulate workspaces query response."""
        workspaces_data = []
        for workspace in self.sim_workspaces.values():
            workspace_dict = {
                "id": workspace.id,
                "name": workspace.name,
                "kind": workspace.kind,
                "description": workspace.description,
                "created_at": workspace.created_at.isoformat()
            }
            workspaces_data.append(workspace_dict)
        
        return {"data": {"workspaces": workspaces_data}}
    
    def _simulate_create_item(self, variables: Optional[Dict] = None) -> Dict[str, Any]:
        """Simulate item creation."""
        if not variables:
            return {"data": {}, "errors": ["Missing variables"]}
        
        board_id = variables.get("board_id")
        group_id = variables.get("group_id")
        item_name = variables.get("item_name")
        column_values = variables.get("column_values", {})
        
        if not all([board_id, group_id, item_name]):
            return {"data": {}, "errors": ["Missing required parameters"]}
        
        # Create new item
        item_id = str(self.sim_item_counter)
        self.sim_item_counter += 1
        
        # Convert column_values to MondayColumnValue objects
        column_value_objects = []
        for col_id, value in column_values.items():
            column_value_objects.append(MondayColumnValue(
                id=col_id,
                title=col_id.replace("_", " ").title(),
                text=str(value) if value else None,
                value=value,
                type="text"  # Simplified for simulation
            ))
        
        item = MondayItem(
            id=item_id,
            name=item_name,
            created_at=datetime.now(),
            group_id=group_id,
            board_id=board_id,
            column_values=column_value_objects,
            complexity_score=float(column_values.get("complexity", 1.0))
        )
        
        # Add item to the appropriate board/group
        if board_id in self.sim_boards:
            for group in self.sim_boards[board_id].groups:
                if group.id == group_id:
                    group.items.append(item)
                    break
        
        return {
            "data": {
                "create_item": {
                    "id": item_id,
                    "name": item_name,
                    "created_at": item.created_at.isoformat(),
                    "creator_id": 1,  # Default to first user
                    "column_values": [cv.dict() for cv in column_value_objects]
                }
            }
        }
    
    def _simulate_update_column(self, variables: Optional[Dict] = None) -> Dict[str, Any]:
        """Simulate column value update."""
        if not variables:
            return {"data": {}, "errors": ["Missing variables"]}
        
        board_id = variables.get("board_id")
        item_id = variables.get("item_id")
        column_id = variables.get("column_id")
        value = variables.get("value")
        
        # Find and update the item
        item_found = False
        if board_id in self.sim_boards:
            for group in self.sim_boards[board_id].groups:
                for item in group.items:
                    if item.id == item_id:
                        # Update or add column value
                        for cv in item.column_values:
                            if cv.id == column_id:
                                cv.value = value
                                cv.text = str(value) if value else None
                                item_found = True
                                break
                        
                        if not item_found:
                            # Add new column value
                            item.column_values.append(MondayColumnValue(
                                id=column_id,
                                title=column_id.replace("_", " ").title(),
                                text=str(value) if value else None,
                                value=value,
                                type="text"
                            ))
                        
                        item.updated_at = datetime.now()
                        item_found = True
                        break
                if item_found:
                    break
        
        if item_found:
            return {
                "data": {
                    "change_column_value": {
                        "id": item_id,
                        "name": "Updated Item",
                        "column_values": [{"id": column_id, "value": value}]
                    }
                }
            }
        else:
            return {"data": {}, "errors": ["Item not found"]}
    
    # Public API methods
    def get_boards(self, board_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Get boards data."""
        query = MondayAPIContracts.get_query("get_boards")
        variables = {"ids": board_ids} if board_ids else None
        
        response = self._make_api_call(query, variables)
        return response.get("data", {}).get("boards", [])
    
    def get_users(self) -> List[Dict[str, Any]]:
        """Get users data."""
        query = MondayAPIContracts.get_query("get_users")
        response = self._make_api_call(query)
        return response.get("data", {}).get("users", [])
    
    def get_workspaces(self) -> List[Dict[str, Any]]:
        """Get workspaces data."""
        query = MondayAPIContracts.get_query("get_workspaces")
        response = self._make_api_call(query)
        return response.get("data", {}).get("workspaces", [])
    
    def create_item(self, board_id: str, group_id: str, item_name: str, 
                   column_values: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Create a new item."""
        mutation = MondayAPIContracts.get_mutation("create_item")
        variables = {
            "board_id": board_id,
            "group_id": group_id,
            "item_name": item_name,
            "column_values": column_values or {}
        }
        
        response = self._make_api_call(mutation, variables)
        return response.get("data", {}).get("create_item", {})
    
    def update_column_value(self, board_id: str, item_id: str, 
                          column_id: str, value: Any) -> Dict[str, Any]:
        """Update a column value for an item."""
        mutation = MondayAPIContracts.get_mutation("update_column_value")
        variables = {
            "board_id": board_id,
            "item_id": item_id,
            "column_id": column_id,
            "value": value
        }
        
        response = self._make_api_call(mutation, variables)
        return response.get("data", {}).get("change_column_value", {})
    
    def get_board_structure(self, board_id: str) -> Optional[MondayBoard]:
        """Get a board's complete structure including groups and items."""
        if self.simulate:
            return self.sim_boards.get(board_id)
        else:
            boards = self.get_boards([board_id])
            if boards:
                # Convert dict to MondayBoard object
                board_data = boards[0]
                # This would need proper conversion logic for real API data
                return MondayBoard(**board_data)
            return None
    
    def get_team_workload(self) -> Dict[int, float]:
        """Calculate current workload for each team member."""
        workload = {}
        
        if self.simulate:
            # Calculate based on simulation data
            for user_id, user in self.sim_users.items():
                total_complexity = 0.0
                for board in self.sim_boards.values():
                    for group in board.groups:
                        for item in group.items:
                            # Check if item is assigned to this user
                            for cv in item.column_values:
                                if cv.id == "people" and cv.value == user_id:
                                    total_complexity += item.complexity_score
                
                workload[user_id] = total_complexity / user.capacity_hours
        
        return workload
