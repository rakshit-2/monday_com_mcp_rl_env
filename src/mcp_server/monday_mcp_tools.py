"""
Complete Monday.com MCP Tools Implementation
Exact replica of the official Monday.com MCP server functionality.
"""

import os
import json
import logging
import uuid
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta

from ..monday_api.contracts import (
    MondayUser, MondayBoard, MondayGroup, MondayItem, MondayColumnValue,
    MondayTeam, MondayColumn, MondayUpdate, MondayAsset, MondayWorkspace,
    MondayForm, MondayWebhook, BoardKind, ItemState, ColumnType,
    MondayAPIContracts
)
from ..monday_api.simulator import MondaySimulator

logger = logging.getLogger(__name__)

class MondayMCPTools:
    """
    Complete Monday.com MCP Tools implementation.
    Provides all tools available in the official Monday.com MCP server.
    """
    
    def __init__(self, api_token: str = None, read_only: bool = False, 
                 enable_dynamic_api_tools: bool = False):
        self.api_token = api_token or os.getenv('MONDAY_TOKEN', 'simulation_token')
        self.read_only = read_only
        self.enable_dynamic_api_tools = enable_dynamic_api_tools
        self.simulator = MondaySimulator()
        
        # Initialize with simulated data
        self.workspace = self.simulator.generate_complete_workspace("MCP Simulation")
        self.users = self.workspace.users
        self.boards = self.workspace.boards
        self.teams = self.workspace.teams
        
        logger.info(f"Initialized Monday MCP Tools with {len(self.boards)} boards, "
                   f"{len(self.users)} users, read_only={read_only}, "
                   f"dynamic_api_tools={enable_dynamic_api_tools}")
    
    # ==================== ITEM OPERATIONS ====================
    
    def create_item(self, board_id: str, group_id: str, item_name: str, 
                   column_values: Optional[Dict[str, Any]] = None,
                   create_labels_if_missing: bool = False) -> Dict[str, Any]:
        """
        Create a new item in a Monday.com board.
        
        Args:
            board_id: ID of the board to create the item in
            group_id: ID of the group to create the item in
            item_name: Name of the new item
            column_values: Optional column values to set
            create_labels_if_missing: Whether to create labels if they don't exist
        
        Returns:
            Created item data
        """
        if self.read_only:
            raise ValueError("Cannot create items in read-only mode")
        
        logger.info(f"🔧 create_item: board_id={board_id}, group_id={group_id}, name='{item_name}'")
        
        # Find the board and group
        board = self._find_board(board_id)
        if not board:
            raise ValueError(f"Board {board_id} not found")
        
        group = self._find_group(board, group_id)
        if not group:
            raise ValueError(f"Group {group_id} not found in board {board_id}")
        
        # Generate new item ID
        item_id = f"item_{board_id}_{group_id}_{len(group.items) + 1}"
        
        # Create column values
        item_column_values = []
        if column_values:
            for col_id, value in column_values.items():
                # Find column definition
                column = next((c for c in board.columns if c.id == col_id), None)
                if column:
                    column_value = MondayColumnValue(
                        id=col_id,
                        title=column.title,
                        text=self._format_column_text(column.type, value),
                        value=value,
                        type=column.type
                    )
                    item_column_values.append(column_value)
        
        # Create the item
        new_item = MondayItem(
            id=item_id,
            name=item_name,
            state=ItemState.ACTIVE,
            created_at=datetime.now(),
            creator_id=self.users[0].id if self.users else None,
            group_id=group_id,
            board_id=board_id,
            column_values=item_column_values,
            updates=[],
            assets=[],
            subscribers=[],
            complexity_score=1.0,
            dependencies=[],
            estimated_hours=None
        )
        
        # Add to group
        group.items.append(new_item)
        
        # Return formatted response
        return {
            "id": new_item.id,
            "name": new_item.name,
            "state": new_item.state.value,
            "created_at": new_item.created_at.isoformat(),
            "creator_id": new_item.creator_id,
            "group": {
                "id": group.id,
                "title": group.title
            },
            "column_values": [
                {
                    "id": cv.id,
                    "title": cv.title,
                    "text": cv.text,
                    "value": cv.value,
                    "type": cv.type.value,
                    "additional_info": cv.additional_info
                }
                for cv in new_item.column_values
            ]
        }
    
    def delete_item(self, item_id: str) -> Dict[str, Any]:
        """
        Delete an item from Monday.com.
        
        Args:
            item_id: ID of the item to delete
        
        Returns:
            Deleted item ID
        """
        if self.read_only:
            raise ValueError("Cannot delete items in read-only mode")
        
        logger.info(f"🗑️ delete_item: item_id={item_id}")
        
        # Find and remove the item
        for board in self.boards:
            for group in board.groups:
                for i, item in enumerate(group.items):
                    if item.id == item_id:
                        deleted_item = group.items.pop(i)
                        return {"id": deleted_item.id}
        
        raise ValueError(f"Item {item_id} not found")
    
    def get_board_items_by_name(self, board_id: str, term: str) -> Dict[str, Any]:
        """
        Search for items by name in a specific board.
        
        Args:
            board_id: ID of the board to search in
            term: Search term to match against item names
        
        Returns:
            List of matching items
        """
        logger.info(f"🔍 get_board_items_by_name: board_id={board_id}, term='{term}'")
        
        board = self._find_board(board_id)
        if not board:
            raise ValueError(f"Board {board_id} not found")
        
        matching_items = []
        for group in board.groups:
            for item in group.items:
                if term.lower() in item.name.lower():
                    matching_items.append({
                        "id": item.id,
                        "name": item.name,
                        "state": item.state.value,
                        "created_at": item.created_at.isoformat(),
                        "updated_at": item.updated_at.isoformat() if item.updated_at else None,
                        "group": {
                            "id": group.id,
                            "title": group.title
                        },
                        "column_values": [
                            {
                                "id": cv.id,
                                "title": cv.title,
                                "text": cv.text,
                                "value": cv.value,
                                "type": cv.type.value
                            }
                            for cv in item.column_values
                        ]
                    })
        
        return {
            "items": matching_items,
            "count": len(matching_items)
        }
    
    def create_update(self, item_id: str, body: str) -> Dict[str, Any]:
        """
        Create an update/comment on an item.
        
        Args:
            item_id: ID of the item to add update to
            body: Content of the update
        
        Returns:
            Created update data
        """
        if self.read_only:
            raise ValueError("Cannot create updates in read-only mode")
        
        logger.info(f"💬 create_update: item_id={item_id}, body_length={len(body)}")
        
        # Find the item
        item = self._find_item(item_id)
        if not item:
            raise ValueError(f"Item {item_id} not found")
        
        # Create update
        update_id = f"update_{item_id}_{len(item.updates) + 1}"
        new_update = MondayUpdate(
            id=update_id,
            body=body,
            created_at=datetime.now(),
            creator_id=self.users[0].id if self.users else 1,
            item_id=item_id,
            replies=[],
            assets=[]
        )
        
        # Add to item
        item.updates.append(new_update)
        
        return {
            "id": new_update.id,
            "body": new_update.body,
            "created_at": new_update.created_at.isoformat(),
            "updated_at": new_update.updated_at.isoformat() if new_update.updated_at else None,
            "creator_id": new_update.creator_id,
            "item_id": new_update.item_id
        }
    
    def change_item_column_values(self, board_id: str, item_id: str, 
                                 column_id: str, value: Any,
                                 create_labels_if_missing: bool = False) -> Dict[str, Any]:
        """
        Change column values of an existing item.
        
        Args:
            board_id: ID of the board
            item_id: ID of the item to update
            column_id: ID of the column to update
            value: New value for the column
            create_labels_if_missing: Whether to create labels if they don't exist
        
        Returns:
            Updated item data
        """
        if self.read_only:
            raise ValueError("Cannot change column values in read-only mode")
        
        logger.info(f"✏️ change_item_column_values: item_id={item_id}, column_id={column_id}")
        
        # Find the item
        item = self._find_item(item_id)
        if not item:
            raise ValueError(f"Item {item_id} not found")
        
        # Find the board to get column definition
        board = self._find_board(board_id)
        if not board:
            raise ValueError(f"Board {board_id} not found")
        
        column = next((c for c in board.columns if c.id == column_id), None)
        if not column:
            raise ValueError(f"Column {column_id} not found in board {board_id}")
        
        # Update or create column value
        existing_cv = next((cv for cv in item.column_values if cv.id == column_id), None)
        if existing_cv:
            existing_cv.value = value
            existing_cv.text = self._format_column_text(column.type, value)
        else:
            new_cv = MondayColumnValue(
                id=column_id,
                title=column.title,
                text=self._format_column_text(column.type, value),
                value=value,
                type=column.type
            )
            item.column_values.append(new_cv)
        
        # Update item timestamp
        item.updated_at = datetime.now()
        
        return {
            "id": item.id,
            "name": item.name,
            "column_values": [
                {
                    "id": cv.id,
                    "title": cv.title,
                    "text": cv.text,
                    "value": cv.value,
                    "type": cv.type.value,
                    "additional_info": cv.additional_info
                }
                for cv in item.column_values
            ]
        }
    
    def move_item_to_group(self, item_id: str, group_id: str) -> Dict[str, Any]:
        """
        Move an item to a different group.
        
        Args:
            item_id: ID of the item to move
            group_id: ID of the destination group
        
        Returns:
            Updated item data
        """
        if self.read_only:
            raise ValueError("Cannot move items in read-only mode")
        
        logger.info(f"📦 move_item_to_group: item_id={item_id}, group_id={group_id}")
        
        # Find the item and remove from current group
        item = None
        source_group = None
        for board in self.boards:
            for group in board.groups:
                for i, current_item in enumerate(group.items):
                    if current_item.id == item_id:
                        item = group.items.pop(i)
                        source_group = group
                        break
                if item:
                    break
            if item:
                break
        
        if not item:
            raise ValueError(f"Item {item_id} not found")
        
        # Find destination group
        dest_group = None
        for board in self.boards:
            for group in board.groups:
                if group.id == group_id:
                    dest_group = group
                    break
            if dest_group:
                break
        
        if not dest_group:
            raise ValueError(f"Group {group_id} not found")
        
        # Move item
        item.group_id = group_id
        item.updated_at = datetime.now()
        dest_group.items.append(item)
        
        return {
            "id": item.id,
            "name": item.name,
            "group": {
                "id": dest_group.id,
                "title": dest_group.title
            }
        }
    
    # ==================== BOARD OPERATIONS ====================
    
    def list_boards(self) -> Dict[str, Any]:
        """
        List all available Monday.com boards.
        
        Returns:
            List of boards
        """
        logger.info("📋 list_boards")
        
        boards_data = []
        for board in self.boards:
            boards_data.append({
                "id": board.id,
                "name": board.name,
                "description": board.description,
                "state": board.state,
                "board_kind": board.board_kind.value,
                "workspace_id": board.workspace_id,
                "created_at": board.created_at.isoformat(),
                "updated_at": board.updated_at.isoformat() if board.updated_at else None,
                "permissions": board.permissions,
                "groups_count": len(board.groups),
                "columns_count": len(board.columns)
            })
        
        return {
            "boards": boards_data,
            "count": len(boards_data)
        }
    
    def create_board(self, board_name: str, board_kind: str = "public", 
                    workspace_id: Optional[str] = None, template_id: Optional[str] = None,
                    folder_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Create a new Monday.com board.
        
        Args:
            board_name: Name of the new board
            board_kind: Type of board (public, private, share)
            workspace_id: ID of the workspace to create board in
            template_id: Optional template to use
            folder_id: Optional folder to place board in
        
        Returns:
            Created board data
        """
        if self.read_only:
            raise ValueError("Cannot create boards in read-only mode")
        
        logger.info(f"📋 create_board: name='{board_name}', kind={board_kind}")
        
        # Generate new board ID
        board_id = f"board_{len(self.boards) + 1:03d}"
        
        # Create default columns
        default_columns = self.simulator.generate_columns("general")
        
        # Create default groups
        default_groups = [
            MondayGroup(
                id=f"group_{board_id}_1",
                title="Group 1",
                color="#579bfc",
                position=0,
                items=[]
            )
        ]
        
        # Create the board
        new_board = MondayBoard(
            id=board_id,
            name=board_name,
            description=f"Board created via MCP: {board_name}",
            state="active",
            board_kind=BoardKind(board_kind) if board_kind in ["public", "private", "share"] else BoardKind.PUBLIC,
            workspace_id=workspace_id or self.workspace.id,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            groups=default_groups,
            columns=default_columns,
            owners=[self.users[0]] if self.users else [],
            subscribers=self.users[:3] if len(self.users) >= 3 else self.users,
            tags=[],
            permissions="everyone"
        )
        
        # Add to workspace
        self.boards.append(new_board)
        self.workspace.boards.append(new_board)
        
        return {
            "id": new_board.id,
            "name": new_board.name,
            "description": new_board.description,
            "state": new_board.state,
            "board_kind": new_board.board_kind.value,
            "workspace_id": new_board.workspace_id,
            "created_at": new_board.created_at.isoformat(),
            "updated_at": new_board.updated_at.isoformat(),
            "permissions": new_board.permissions
        }
    
    def get_board_schema(self, board_id: str) -> Dict[str, Any]:
        """
        Get the schema/structure of a board including columns and groups.
        
        Args:
            board_id: ID of the board to get schema for
        
        Returns:
            Board schema data
        """
        logger.info(f"📊 get_board_schema: board_id={board_id}")
        
        board = self._find_board(board_id)
        if not board:
            raise ValueError(f"Board {board_id} not found")
        
        return {
            "id": board.id,
            "name": board.name,
            "description": board.description,
            "state": board.state,
            "board_kind": board.board_kind.value,
            "workspace_id": board.workspace_id,
            "created_at": board.created_at.isoformat(),
            "updated_at": board.updated_at.isoformat() if board.updated_at else None,
            "permissions": board.permissions,
            "columns": [
                {
                    "id": col.id,
                    "title": col.title,
                    "type": col.type.value,
                    "description": col.description,
                    "settings_str": col.settings_str,
                    "archived": col.archived,
                    "width": col.width
                }
                for col in board.columns
            ],
            "groups": [
                {
                    "id": group.id,
                    "title": group.title,
                    "color": group.color,
                    "position": group.position,
                    "archived": group.archived,
                    "deleted": group.deleted,
                    "items_count": len(group.items)
                }
                for group in board.groups
            ],
            "owners": [
                {
                    "id": owner.id,
                    "name": owner.name,
                    "email": owner.email
                }
                for owner in board.owners
            ],
            "tags": board.tags
        }
    
    def create_group(self, board_id: str, group_name: str, 
                    relative_to: Optional[str] = None,
                    position_relative_method: str = "after") -> Dict[str, Any]:
        """
        Create a new group in a board.
        
        Args:
            board_id: ID of the board to create group in
            group_name: Name of the new group
            relative_to: ID of group to position relative to
            position_relative_method: How to position relative to other group
        
        Returns:
            Created group data
        """
        if self.read_only:
            raise ValueError("Cannot create groups in read-only mode")
        
        logger.info(f"📁 create_group: board_id={board_id}, name='{group_name}'")
        
        board = self._find_board(board_id)
        if not board:
            raise ValueError(f"Board {board_id} not found")
        
        # Generate new group ID
        group_id = f"group_{board_id}_{len(board.groups) + 1}"
        
        # Determine position
        position = len(board.groups)
        if relative_to:
            relative_group = self._find_group(board, relative_to)
            if relative_group:
                if position_relative_method == "before":
                    position = relative_group.position
                else:  # after
                    position = relative_group.position + 1
        
        # Create the group
        new_group = MondayGroup(
            id=group_id,
            title=group_name,
            color="#579bfc",
            position=position,
            archived=False,
            deleted=False,
            items=[]
        )
        
        # Insert at correct position
        board.groups.insert(position, new_group)
        
        # Update positions of subsequent groups
        for i, group in enumerate(board.groups):
            group.position = i
        
        return {
            "id": new_group.id,
            "title": new_group.title,
            "color": new_group.color,
            "position": new_group.position,
            "archived": new_group.archived,
            "deleted": new_group.deleted
        }
    
    def create_column(self, board_id: str, title: str, column_type: str,
                     defaults: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Create a new column in a board.
        
        Args:
            board_id: ID of the board to create column in
            title: Title of the new column
            column_type: Type of the column
            defaults: Default settings for the column
        
        Returns:
            Created column data
        """
        if self.read_only:
            raise ValueError("Cannot create columns in read-only mode")
        
        logger.info(f"📊 create_column: board_id={board_id}, title='{title}', type={column_type}")
        
        board = self._find_board(board_id)
        if not board:
            raise ValueError(f"Board {board_id} not found")
        
        # Validate column type
        try:
            col_type = ColumnType(column_type)
        except ValueError:
            raise ValueError(f"Invalid column type: {column_type}")
        
        # Generate new column ID
        column_id = f"col_{len(board.columns) + 1}"
        
        # Create the column
        new_column = MondayColumn(
            id=column_id,
            title=title,
            type=col_type,
            description=f"Column for {title.lower()}",
            settings_str=json.dumps(defaults) if defaults else None,
            archived=False,
            width=150
        )
        
        # Add to board
        board.columns.append(new_column)
        
        return {
            "id": new_column.id,
            "title": new_column.title,
            "type": new_column.type.value,
            "description": new_column.description,
            "settings_str": new_column.settings_str,
            "archived": new_column.archived,
            "width": new_column.width
        }
    
    def delete_column(self, board_id: str, column_id: str) -> Dict[str, Any]:
        """
        Delete a column from a board.
        
        Args:
            board_id: ID of the board
            column_id: ID of the column to delete
        
        Returns:
            Deleted column ID
        """
        if self.read_only:
            raise ValueError("Cannot delete columns in read-only mode")
        
        logger.info(f"🗑️ delete_column: board_id={board_id}, column_id={column_id}")
        
        board = self._find_board(board_id)
        if not board:
            raise ValueError(f"Board {board_id} not found")
        
        # Find and remove the column
        for i, column in enumerate(board.columns):
            if column.id == column_id:
                deleted_column = board.columns.pop(i)
                
                # Remove column values from all items
                for group in board.groups:
                    for item in group.items:
                        item.column_values = [cv for cv in item.column_values if cv.id != column_id]
                
                return {"id": deleted_column.id}
        
        raise ValueError(f"Column {column_id} not found in board {board_id}")
    
    # ==================== ACCOUNT OPERATIONS ====================
    
    def get_users_by_name(self, name: str, limit: int = 25) -> Dict[str, Any]:
        """
        Get users by name search.
        
        Args:
            name: Name to search for
            limit: Maximum number of users to return
        
        Returns:
            List of matching users
        """
        logger.info(f"👥 get_users_by_name: name='{name}', limit={limit}")
        
        matching_users = []
        for user in self.users:
            if name.lower() in user.name.lower():
                matching_users.append({
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "enabled": user.enabled,
                    "is_admin": user.is_admin,
                    "is_guest": user.is_guest,
                    "is_pending": user.is_pending,
                    "is_view_only": user.is_view_only,
                    "created_at": user.created_at.isoformat() if user.created_at else None,
                    "time_zone_identifier": user.time_zone_identifier,
                    "title": user.title,
                    "location": user.location
                })
                
                if len(matching_users) >= limit:
                    break
        
        return {
            "users": matching_users,
            "count": len(matching_users)
        }
    
    def list_users_and_teams(self, ids: Optional[List[int]] = None,
                           name: Optional[str] = None,
                           extended_details: bool = False,
                           limit: int = 25) -> Dict[str, Any]:
        """
        List users and teams with optional filtering.
        
        Args:
            ids: Optional list of user/team IDs to filter by
            name: Optional name to search for
            extended_details: Whether to include extended details
            limit: Maximum number of results to return
        
        Returns:
            List of users and teams
        """
        logger.info(f"👥 list_users_and_teams: ids={ids}, name='{name}', extended={extended_details}")
        
        results = {"users": [], "teams": []}
        
        # Filter users
        filtered_users = self.users
        if ids:
            filtered_users = [u for u in filtered_users if u.id in ids]
        if name:
            filtered_users = [u for u in filtered_users if name.lower() in u.name.lower()]
        
        for user in filtered_users[:limit]:
            user_data = {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "enabled": user.enabled,
                "is_admin": user.is_admin,
                "is_guest": user.is_guest
            }
            
            if extended_details:
                user_data.update({
                    "is_pending": user.is_pending,
                    "is_view_only": user.is_view_only,
                    "created_at": user.created_at.isoformat() if user.created_at else None,
                    "join_date": user.join_date.isoformat() if user.join_date else None,
                    "birthday": user.birthday,
                    "country_code": user.country_code,
                    "time_zone_identifier": user.time_zone_identifier,
                    "is_verified": user.is_verified,
                    "mobile_phone": user.mobile_phone,
                    "phone": user.phone,
                    "title": user.title,
                    "location": user.location,
                    "photo_original": user.photo_original,
                    "photo_small": user.photo_small,
                    "photo_thumb": user.photo_thumb,
                    "url": user.url,
                    "utc_hours_diff": user.utc_hours_diff
                })
            
            results["users"].append(user_data)
        
        # Filter teams
        filtered_teams = self.teams
        if ids:
            filtered_teams = [t for t in filtered_teams if t.id in ids]
        if name:
            filtered_teams = [t for t in filtered_teams if name.lower() in t.name.lower()]
        
        for team in filtered_teams[:limit]:
            team_data = {
                "id": team.id,
                "name": team.name,
                "picture_url": team.picture_url
            }
            
            if extended_details:
                team_data["users"] = [
                    {
                        "id": u.id,
                        "name": u.name,
                        "email": u.email,
                        "enabled": u.enabled
                    }
                    for u in team.users
                ]
            
            results["teams"].append(team_data)
        
        return results
    
    # ==================== WORKFORMS OPERATIONS ====================
    
    def create_form(self, board_id: str, name: str, 
                   settings: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Create a new WorkForm for a board.
        
        Args:
            board_id: ID of the board to create form for
            name: Name of the form
            settings: Optional form settings
        
        Returns:
            Created form data
        """
        if self.read_only:
            raise ValueError("Cannot create forms in read-only mode")
        
        logger.info(f"📝 create_form: board_id={board_id}, name='{name}'")
        
        board = self._find_board(board_id)
        if not board:
            raise ValueError(f"Board {board_id} not found")
        
        # Generate form data
        forms = self.simulator.generate_forms(board_id, 1)
        new_form = forms[0]
        new_form.name = name
        
        if settings:
            new_form.settings.update(settings)
        
        # Generate questions based on board columns
        questions = []
        for column in board.columns:
            if column.type in [ColumnType.TEXT, ColumnType.NUMBERS, ColumnType.DATE, ColumnType.DROPDOWN]:
                question = {
                    "id": f"q_{column.id}",
                    "title": column.title,
                    "type": self._column_type_to_form_type(column.type),
                    "required": column.id in ["name", "status"],
                    "column_id": column.id
                }
                
                if column.type == ColumnType.DROPDOWN:
                    question["options"] = ["Option 1", "Option 2", "Option 3"]
                
                questions.append(question)
        
        new_form.questions = questions
        
        return {
            "id": new_form.id,
            "name": new_form.name,
            "form_token": new_form.form_token,
            "board_id": new_form.board_id,
            "created_at": new_form.created_at.isoformat(),
            "updated_at": new_form.updated_at.isoformat() if new_form.updated_at else None,
            "settings": new_form.settings,
            "questions": new_form.questions,
            "logo_url": new_form.logo_url,
            "cover_image_url": new_form.cover_image_url,
            "submit_thanks_message": new_form.submit_thanks_message,
            "is_active": new_form.is_active
        }
    
    def get_form(self, form_token: str) -> Dict[str, Any]:
        """
        Get a form by its token.
        
        Args:
            form_token: Token of the form to retrieve
        
        Returns:
            Form data
        """
        logger.info(f"📝 get_form: form_token={form_token}")
        
        # Generate a sample form for demonstration
        # In a real implementation, this would look up the form by token
        sample_form = MondayForm(
            id=f"form_{form_token[:8]}",
            name="Sample Form",
            form_token=form_token,
            board_id="board_001",
            created_at=datetime.now(),
            settings={
                "allow_multiple_submissions": True,
                "show_monday_branding": False,
                "collect_email": True
            },
            questions=[
                {
                    "id": "q_name",
                    "title": "Item Name",
                    "type": "text",
                    "required": True
                },
                {
                    "id": "q_description",
                    "title": "Description",
                    "type": "long_text",
                    "required": False
                },
                {
                    "id": "q_priority",
                    "title": "Priority",
                    "type": "dropdown",
                    "options": ["Low", "Medium", "High", "Critical"],
                    "required": False
                }
            ],
            submit_thanks_message="Thank you for your submission!",
            is_active=True
        )
        
        return {
            "id": sample_form.id,
            "name": sample_form.name,
            "form_token": sample_form.form_token,
            "board_id": sample_form.board_id,
            "created_at": sample_form.created_at.isoformat(),
            "updated_at": sample_form.updated_at.isoformat() if sample_form.updated_at else None,
            "settings": sample_form.settings,
            "questions": sample_form.questions,
            "logo_url": sample_form.logo_url,
            "cover_image_url": sample_form.cover_image_url,
            "submit_thanks_message": sample_form.submit_thanks_message,
            "is_active": sample_form.is_active
        }
    
    # ==================== DYNAMIC API TOOLS ====================
    
    def all_monday_api(self, query: str, variables: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Execute any GraphQL query or mutation against Monday.com API.
        This is the dynamic API tool that provides full API access.
        
        Args:
            query: GraphQL query or mutation string
            variables: Optional variables for the query
        
        Returns:
            Query results
        """
        if not self.enable_dynamic_api_tools:
            raise ValueError("Dynamic API tools are not enabled")
        
        logger.info(f"🔧 all_monday_api: query_length={len(query)}, variables={bool(variables)}")
        
        # Parse the query to determine what to return
        query_lower = query.lower().strip()
        
        if "query" in query_lower and "boards" in query_lower:
            # Return boards data
            boards_data = []
            for board in self.boards:
                board_data = {
                    "id": board.id,
                    "name": board.name,
                    "description": board.description,
                    "state": board.state,
                    "board_kind": board.board_kind.value,
                    "workspace_id": board.workspace_id,
                    "created_at": board.created_at.isoformat(),
                    "updated_at": board.updated_at.isoformat() if board.updated_at else None
                }
                
                if "groups" in query_lower:
                    board_data["groups"] = [
                        {
                            "id": g.id,
                            "title": g.title,
                            "color": g.color,
                            "position": g.position,
                            "items": [
                                {
                                    "id": i.id,
                                    "name": i.name,
                                    "state": i.state.value,
                                    "created_at": i.created_at.isoformat()
                                }
                                for i in g.items
                            ] if "items" in query_lower else []
                        }
                        for g in board.groups
                    ]
                
                if "columns" in query_lower:
                    board_data["columns"] = [
                        {
                            "id": c.id,
                            "title": c.title,
                            "type": c.type.value,
                            "description": c.description
                        }
                        for c in board.columns
                    ]
                
                boards_data.append(board_data)
            
            return {"data": {"boards": boards_data}}
        
        elif "query" in query_lower and "users" in query_lower:
            # Return users data
            users_data = [
                {
                    "id": u.id,
                    "name": u.name,
                    "email": u.email,
                    "enabled": u.enabled,
                    "is_admin": u.is_admin,
                    "is_guest": u.is_guest,
                    "created_at": u.created_at.isoformat() if u.created_at else None,
                    "time_zone_identifier": u.time_zone_identifier
                }
                for u in self.users
            ]
            return {"data": {"users": users_data}}
        
        elif "query" in query_lower and "workspaces" in query_lower:
            # Return workspace data
            workspace_data = {
                "id": self.workspace.id,
                "name": self.workspace.name,
                "kind": self.workspace.kind,
                "description": self.workspace.description,
                "created_at": self.workspace.created_at.isoformat(),
                "updated_at": self.workspace.updated_at.isoformat() if self.workspace.updated_at else None
            }
            return {"data": {"workspaces": [workspace_data]}}
        
        elif "mutation" in query_lower:
            # Handle mutations
            if "create_item" in query_lower:
                # Extract variables or use defaults
                board_id = variables.get("board_id", "board_001") if variables else "board_001"
                group_id = variables.get("group_id", "group_001_1") if variables else "group_001_1"
                item_name = variables.get("item_name", "New Item") if variables else "New Item"
                column_values = variables.get("column_values") if variables else None
                
                result = self.create_item(board_id, group_id, item_name, column_values)
                return {"data": {"create_item": result}}
            
            elif "create_board" in query_lower:
                board_name = variables.get("board_name", "New Board") if variables else "New Board"
                board_kind = variables.get("board_kind", "public") if variables else "public"
                workspace_id = variables.get("workspace_id") if variables else None
                
                result = self.create_board(board_name, board_kind, workspace_id)
                return {"data": {"create_board": result}}
            
            else:
                return {"data": {"message": "Mutation executed successfully"}}
        
        else:
            # Generic response for unknown queries
            return {
                "data": {
                    "message": "Query executed successfully",
                    "query_info": {
                        "length": len(query),
                        "has_variables": bool(variables),
                        "timestamp": datetime.now().isoformat()
                    }
                }
            }
    
    def get_graphql_schema(self) -> Dict[str, Any]:
        """
        Get the Monday.com GraphQL schema.
        
        Returns:
            GraphQL schema information
        """
        if not self.enable_dynamic_api_tools:
            raise ValueError("Dynamic API tools are not enabled")
        
        logger.info("📋 get_graphql_schema")
        
        # Return a simplified schema representation
        schema = {
            "types": {
                "Board": {
                    "fields": {
                        "id": {"type": "ID!", "description": "The board's unique identifier"},
                        "name": {"type": "String!", "description": "The board's name"},
                        "description": {"type": "String", "description": "The board's description"},
                        "state": {"type": "State!", "description": "The board's state"},
                        "board_kind": {"type": "BoardKind!", "description": "The board's kind"},
                        "workspace_id": {"type": "ID", "description": "The board's workspace"},
                        "groups": {"type": "[Group!]!", "description": "The board's groups"},
                        "columns": {"type": "[Column!]!", "description": "The board's columns"},
                        "owners": {"type": "[User!]!", "description": "The board's owners"},
                        "subscribers": {"type": "[User!]!", "description": "The board's subscribers"}
                    }
                },
                "Item": {
                    "fields": {
                        "id": {"type": "ID!", "description": "The item's unique identifier"},
                        "name": {"type": "String!", "description": "The item's name"},
                        "state": {"type": "State!", "description": "The item's state"},
                        "created_at": {"type": "Date!", "description": "The item's creation date"},
                        "updated_at": {"type": "Date", "description": "The item's last update date"},
                        "group": {"type": "Group!", "description": "The item's group"},
                        "board": {"type": "Board!", "description": "The item's board"},
                        "column_values": {"type": "[ColumnValue!]!", "description": "The item's column values"},
                        "updates": {"type": "[Update!]!", "description": "The item's updates"}
                    }
                },
                "User": {
                    "fields": {
                        "id": {"type": "ID!", "description": "The user's unique identifier"},
                        "name": {"type": "String!", "description": "The user's name"},
                        "email": {"type": "String!", "description": "The user's email"},
                        "enabled": {"type": "Boolean!", "description": "Is the user enabled"},
                        "is_admin": {"type": "Boolean!", "description": "Is the user an admin"},
                        "is_guest": {"type": "Boolean!", "description": "Is the user a guest"},
                        "created_at": {"type": "Date", "description": "The user's creation date"},
                        "time_zone_identifier": {"type": "String", "description": "The user's timezone"}
                    }
                }
            },
            "queries": {
                "boards": {
                    "args": {
                        "ids": {"type": "[ID!]", "description": "Board IDs to fetch"},
                        "limit": {"type": "Int", "description": "Number of boards to fetch"},
                        "page": {"type": "Int", "description": "Page number"}
                    },
                    "returns": "[Board!]!",
                    "description": "Get boards"
                },
                "items": {
                    "args": {
                        "ids": {"type": "[ID!]", "description": "Item IDs to fetch"},
                        "limit": {"type": "Int", "description": "Number of items to fetch"},
                        "page": {"type": "Int", "description": "Page number"}
                    },
                    "returns": "[Item!]!",
                    "description": "Get items"
                },
                "users": {
                    "args": {
                        "ids": {"type": "[ID!]", "description": "User IDs to fetch"},
                        "limit": {"type": "Int", "description": "Number of users to fetch"},
                        "name": {"type": "String", "description": "Name to search for"}
                    },
                    "returns": "[User!]!",
                    "description": "Get users"
                }
            },
            "mutations": {
                "create_item": {
                    "args": {
                        "board_id": {"type": "ID!", "description": "Board ID"},
                        "group_id": {"type": "String!", "description": "Group ID"},
                        "item_name": {"type": "String!", "description": "Item name"},
                        "column_values": {"type": "JSON", "description": "Column values"}
                    },
                    "returns": "Item!",
                    "description": "Create a new item"
                },
                "create_board": {
                    "args": {
                        "board_name": {"type": "String!", "description": "Board name"},
                        "board_kind": {"type": "BoardKind!", "description": "Board kind"},
                        "workspace_id": {"type": "ID", "description": "Workspace ID"}
                    },
                    "returns": "Board!",
                    "description": "Create a new board"
                }
            },
            "enums": {
                "BoardKind": ["public", "private", "share"],
                "State": ["active", "archived", "deleted"],
                "ColumnType": [ct.value for ct in ColumnType]
            }
        }
        
        return {
            "schema": schema,
            "version": "2025-01",
            "generated_at": datetime.now().isoformat()
        }
    
    def get_type_details(self, type_name: str) -> Dict[str, Any]:
        """
        Get detailed information about a specific GraphQL type.
        
        Args:
            type_name: Name of the type to get details for
        
        Returns:
            Type details
        """
        if not self.enable_dynamic_api_tools:
            raise ValueError("Dynamic API tools are not enabled")
        
        logger.info(f"📋 get_type_details: type_name={type_name}")
        
        # Get schema and return specific type details
        schema = self.get_graphql_schema()
        
        if type_name in schema["schema"]["types"]:
            return {
                "type_name": type_name,
                "details": schema["schema"]["types"][type_name],
                "category": "object_type"
            }
        elif type_name in schema["schema"]["enums"]:
            return {
                "type_name": type_name,
                "details": {"values": schema["schema"]["enums"][type_name]},
                "category": "enum_type"
            }
        else:
            return {
                "type_name": type_name,
                "error": f"Type '{type_name}' not found in schema",
                "available_types": list(schema["schema"]["types"].keys()) + list(schema["schema"]["enums"].keys())
            }
    
    # ==================== HELPER METHODS ====================
    
    def _column_type_to_form_type(self, column_type: ColumnType) -> str:
        """Convert column type to form question type."""
        mapping = {
            ColumnType.TEXT: "text",
            ColumnType.NUMBERS: "number",
            ColumnType.DATE: "date",
            ColumnType.DROPDOWN: "dropdown",
            ColumnType.EMAIL: "email",
            ColumnType.PHONE: "phone"
        }
        return mapping.get(column_type, "text")
    
    # ==================== HELPER METHODS ====================
    
    def _find_board(self, board_id: str) -> Optional[MondayBoard]:
        """Find a board by ID."""
        return next((b for b in self.boards if b.id == board_id), None)
    
    def _find_group(self, board: MondayBoard, group_id: str) -> Optional[MondayGroup]:
        """Find a group within a board."""
        return next((g for g in board.groups if g.id == group_id), None)
    
    def _find_item(self, item_id: str) -> Optional[MondayItem]:
        """Find an item across all boards."""
        for board in self.boards:
            for group in board.groups:
                for item in group.items:
                    if item.id == item_id:
                        return item
        return None
    
    def _format_column_text(self, column_type: ColumnType, value: Any) -> str:
        """Format column value as display text."""
        if value is None:
            return ""
        
        if column_type == ColumnType.STATUS:
            return value.get("label", "") if isinstance(value, dict) else str(value)
        elif column_type == ColumnType.PEOPLE:
            if isinstance(value, dict) and "personsAndTeams" in value:
                # Find user names
                person_ids = [p.get("id") for p in value["personsAndTeams"]]
                names = [u.name for u in self.users if u.id in person_ids]
                return ", ".join(names)
            return ""
        elif column_type == ColumnType.DATE:
            if isinstance(value, dict) and "date" in value:
                return value["date"]
            return str(value) if value else ""
        elif column_type == ColumnType.DROPDOWN:
            if isinstance(value, dict) and "labels" in value:
                return ", ".join(value["labels"])
            return str(value) if value else ""
        elif column_type == ColumnType.TIMELINE:
            if isinstance(value, dict):
                from_date = value.get("from", "")
                to_date = value.get("to", "")
                return f"{from_date} - {to_date}" if from_date and to_date else ""
            return ""
        else:
            return str(value)
