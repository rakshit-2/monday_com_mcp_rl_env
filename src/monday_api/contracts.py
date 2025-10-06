"""
Monday.com API contracts and schema definitions.
This module provides complete API structure matching the official Monday MCP.
"""

from typing import Dict, List, Any, Optional, Union
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class BoardKind(str, Enum):
    """Board visibility types."""
    PUBLIC = "public"
    PRIVATE = "private"
    SHARE = "share"


class ItemState(str, Enum):
    """Item states."""
    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"


class ColumnType(str, Enum):
    """Column types supported by Monday.com."""
    STATUS = "status"
    PEOPLE = "people"
    DATE = "date"
    NUMBERS = "numbers"
    TEXT = "text"
    DROPDOWN = "dropdown"
    TIMELINE = "timeline"
    CHECKBOX = "checkbox"
    RATING = "rating"
    PROGRESS = "progress"
    EMAIL = "email"
    PHONE = "phone"
    LINK = "link"
    LOCATION = "location"
    FILE = "file"
    TAGS = "tags"
    HOUR = "hour"
    WEEK = "week"
    DEPENDENCY = "dependency"
    FORMULA = "formula"
    AUTONUMBER = "autonumber"
    CREATION_LOG = "creation_log"
    LAST_UPDATED = "last_updated"
    MIRROR = "mirror"
    CONNECT_BOARDS = "connect_boards"
    VOTE = "vote"
    WORLD_CLOCK = "world_clock"
    COUNTRY = "country"
    SUBTASKS = "subtasks"
    TEAM = "team"
    BUTTON = "button"
    COLOR_PICKER = "color_picker"
    DOC = "doc"


class MondayUser(BaseModel):
    """Monday.com user representation."""
    id: int
    name: str
    email: str
    enabled: bool = True
    is_admin: bool = False
    is_guest: bool = False
    is_pending: bool = False
    is_view_only: bool = False
    created_at: Optional[datetime] = None
    join_date: Optional[datetime] = None
    birthday: Optional[str] = None
    country_code: Optional[str] = None
    time_zone_identifier: str = "UTC"
    is_verified: bool = True
    mobile_phone: Optional[str] = None
    phone: Optional[str] = None
    title: Optional[str] = None
    location: Optional[str] = None
    photo_original: Optional[str] = None
    photo_small: Optional[str] = None
    photo_thumb: Optional[str] = None
    photo_thumb_small: Optional[str] = None
    url: Optional[str] = None
    utc_hours_diff: int = 0
    # Custom fields for RL optimization
    capacity_hours: float = 8.0
    skills: List[str] = []
    current_workload: float = 0.0


class MondayTeam(BaseModel):
    """Monday.com team representation."""
    id: int
    name: str
    picture_url: Optional[str] = None
    users: List[MondayUser] = []


class MondayColumn(BaseModel):
    """Monday.com column definition."""
    id: str
    title: str
    type: ColumnType
    description: Optional[str] = None
    settings_str: Optional[str] = None
    archived: bool = False
    width: Optional[int] = None


class MondayColumnValue(BaseModel):
    """Monday.com column value representation."""
    id: str
    title: str
    text: Optional[str] = None
    value: Optional[Any] = None
    type: ColumnType
    additional_info: Optional[str] = None


class MondayUpdate(BaseModel):
    """Monday.com update/comment representation."""
    id: str
    body: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    creator_id: int
    item_id: str
    replies: List["MondayUpdate"] = []
    assets: List[Dict[str, Any]] = []


class MondayAsset(BaseModel):
    """Monday.com file asset representation."""
    id: str
    name: str
    url: str
    file_extension: str
    file_size: int
    created_at: datetime
    uploaded_by: MondayUser


class MondayItem(BaseModel):
    """Monday.com item (task) representation."""
    id: str
    name: str
    state: ItemState = ItemState.ACTIVE
    created_at: datetime
    updated_at: Optional[datetime] = None
    creator_id: Optional[int] = None
    creator: Optional[MondayUser] = None
    group_id: str
    board_id: str
    column_values: List[MondayColumnValue] = []
    updates: List[MondayUpdate] = []
    assets: List[MondayAsset] = []
    subscribers: List[MondayUser] = []
    # Custom fields for RL optimization
    complexity_score: float = 1.0
    dependencies: List[str] = []
    estimated_hours: Optional[float] = None


class MondayGroup(BaseModel):
    """Monday.com group representation."""
    id: str
    title: str
    color: str = "#579bfc"
    position: int = 0
    archived: bool = False
    deleted: bool = False
    items: List[MondayItem] = []


class MondayBoard(BaseModel):
    """Monday.com board representation."""
    id: str
    name: str
    description: Optional[str] = None
    state: str = "active"
    board_kind: BoardKind = BoardKind.PUBLIC
    board_folder_id: Optional[int] = None
    workspace_id: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    groups: List[MondayGroup] = []
    columns: List[MondayColumn] = []
    owners: List[MondayUser] = []
    subscribers: List[MondayUser] = []
    tags: List[Dict[str, Any]] = []
    top_group: Optional[MondayGroup] = None
    permissions: str = "everyone"


class MondayWorkspace(BaseModel):
    """Monday.com workspace representation."""
    id: str
    name: str
    kind: str = "open"
    description: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    boards: List[MondayBoard] = []
    users: List[MondayUser] = []
    teams: List[MondayTeam] = []
    settings: Dict[str, Any] = {}


class MondayForm(BaseModel):
    """Monday.com WorkForm representation."""
    id: str
    name: str
    form_token: str
    board_id: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    settings: Dict[str, Any] = {}
    questions: List[Dict[str, Any]] = []
    logo_url: Optional[str] = None
    cover_image_url: Optional[str] = None
    submit_thanks_message: str = "Thank you for your submission!"
    is_active: bool = True


class MondayWebhook(BaseModel):
    """Monday.com webhook representation."""
    id: str
    board_id: str
    url: str
    event: str
    config: Dict[str, Any] = {}
    created_at: datetime
    updated_at: Optional[datetime] = None


class MondayAPIContracts:
    """
    Container for Monday.com API contracts and operations.
    Complete API structure matching the official Monday MCP.
    """
    
    # GraphQL Query Templates
    QUERIES = {
        "get_boards": """
        query GetBoards($ids: [ID!], $limit: Int, $page: Int) {
            boards(ids: $ids, limit: $limit, page: $page) {
                id
                name
                description
                state
                board_kind
                board_folder_id
                workspace_id
                created_at
                updated_at
                permissions
                columns {
                    id
                    title
                    type
                    description
                    settings_str
                    archived
                    width
                }
                groups {
                    id
                    title
                    color
                    position
                    archived
                    deleted
                    items {
                        id
                        name
                        state
                        created_at
                        updated_at
                        creator_id
                        column_values {
                            id
                            title
                            text
                            value
                            type
                            additional_info
                        }
                        updates {
                            id
                            body
                            created_at
                            creator_id
                        }
                        assets {
                            id
                            name
                            url
                            file_extension
                            file_size
                        }
                    }
                }
                owners {
                    id
                    name
                    email
                    enabled
                    is_admin
                    is_guest
                    created_at
                    time_zone_identifier
                }
                subscribers {
                    id
                    name
                    email
                    enabled
                }
                tags {
                    id
                    name
                    color
                }
            }
        }
        """,
        
        "get_items": """
        query GetItems($ids: [ID!], $limit: Int, $page: Int) {
            items(ids: $ids, limit: $limit, page: $page) {
                id
                name
                state
                created_at
                updated_at
                creator_id
                group {
                    id
                    title
                }
                board {
                    id
                    name
                }
                column_values {
                    id
                    title
                    text
                    value
                    type
                    additional_info
                }
                updates {
                    id
                    body
                    created_at
                    updated_at
                    creator_id
                    replies {
                        id
                        body
                        created_at
                        creator_id
                    }
                }
                assets {
                    id
                    name
                    url
                    file_extension
                    file_size
                    created_at
                }
                subscribers {
                    id
                    name
                    email
                }
            }
        }
        """,
        
        "get_users": """
        query GetUsers($ids: [ID!], $limit: Int, $page: Int, $name: String) {
            users(ids: $ids, limit: $limit, page: $page, name: $name) {
                id
                name
                email
                enabled
                is_admin
                is_guest
                is_pending
                is_view_only
                created_at
                join_date
                birthday
                country_code
                time_zone_identifier
                is_verified
                mobile_phone
                phone
                title
                location
                photo_original
                photo_small
                photo_thumb
                photo_thumb_small
                url
                utc_hours_diff
            }
        }
        """,
        
        "get_teams": """
        query GetTeams($ids: [ID!]) {
            teams(ids: $ids) {
                id
                name
                picture_url
                users {
                    id
                    name
                    email
                    enabled
                }
            }
        }
        """,
        
        "get_workspaces": """
        query GetWorkspaces($ids: [ID!], $limit: Int, $page: Int) {
            workspaces(ids: $ids, limit: $limit, page: $page) {
                id
                name
                kind
                description
                created_at
                updated_at
                settings
                users {
                    id
                    name
                    email
                }
                teams {
                    id
                    name
                    picture_url
                }
            }
        }
        """,
        
        "get_forms": """
        query GetForms($board_id: ID!) {
            forms(board_id: $board_id) {
                id
                name
                form_token
                board_id
                created_at
                updated_at
                settings
                questions
                logo_url
                cover_image_url
                submit_thanks_message
                is_active
            }
        }
        """,
        
        "search_items_by_name": """
        query SearchItemsByName($board_id: ID!, $term: String!) {
            boards(ids: [$board_id]) {
                items_page(query_params: {rules: [{column_id: "name", compare_value: [$term], operator: contains_text}]}) {
                    items {
                        id
                        name
                        state
                        created_at
                        updated_at
                        group {
                            id
                            title
                        }
                        column_values {
                            id
                            title
                            text
                            value
                            type
                        }
                    }
                }
            }
        }
        """
    }
    
    # GraphQL Mutation Templates
    MUTATIONS = {
        "create_item": """
        mutation CreateItem($board_id: ID!, $group_id: String!, $item_name: String!, $column_values: JSON, $create_labels_if_missing: Boolean) {
            create_item(
                board_id: $board_id,
                group_id: $group_id,
                item_name: $item_name,
                column_values: $column_values,
                create_labels_if_missing: $create_labels_if_missing
            ) {
                id
                name
                state
                created_at
                creator_id
                group {
                    id
                    title
                }
                column_values {
                    id
                    title
                    text
                    value
                    type
                    additional_info
                }
            }
        }
        """,
        
        "delete_item": """
        mutation DeleteItem($item_id: ID!) {
            delete_item(item_id: $item_id) {
                id
            }
        }
        """,
        
        "change_column_value": """
        mutation ChangeColumnValue($board_id: ID!, $item_id: ID!, $column_id: String!, $value: JSON!, $create_labels_if_missing: Boolean) {
            change_column_value(
                board_id: $board_id,
                item_id: $item_id,
                column_id: $column_id,
                value: $value,
                create_labels_if_missing: $create_labels_if_missing
            ) {
                id
                name
                column_values {
                    id
                    title
                    text
                    value
                    type
                    additional_info
                }
            }
        }
        """,
        
        "move_item_to_group": """
        mutation MoveItemToGroup($item_id: ID!, $group_id: String!) {
            move_item_to_group(item_id: $item_id, group_id: $group_id) {
                id
                name
                group {
                    id
                    title
                }
            }
        }
        """,
        
        "create_update": """
        mutation CreateUpdate($item_id: ID!, $body: String!) {
            create_update(item_id: $item_id, body: $body) {
                id
                body
                created_at
                updated_at
                creator_id
                item_id
            }
        }
        """,
        
        "create_board": """
        mutation CreateBoard($board_name: String!, $board_kind: BoardKind!, $workspace_id: ID, $template_id: ID, $folder_id: ID) {
            create_board(
                board_name: $board_name,
                board_kind: $board_kind,
                workspace_id: $workspace_id,
                template_id: $template_id,
                folder_id: $folder_id
            ) {
                id
                name
                description
                state
                board_kind
                workspace_id
                created_at
                updated_at
                permissions
            }
        }
        """,
        
        "create_group": """
        mutation CreateGroup($board_id: ID!, $group_name: String!, $relative_to: String, $position_relative_method: PositionRelative) {
            create_group(
                board_id: $board_id,
                group_name: $group_name,
                relative_to: $relative_to,
                position_relative_method: $position_relative_method
            ) {
                id
                title
                color
                position
                archived
                deleted
            }
        }
        """,
        
        "create_column": """
        mutation CreateColumn($board_id: ID!, $title: String!, $column_type: ColumnType!, $defaults: JSON) {
            create_column(
                board_id: $board_id,
                title: $title,
                column_type: $column_type,
                defaults: $defaults
            ) {
                id
                title
                type
                description
                settings_str
                archived
                width
            }
        }
        """,
        
        "delete_column": """
        mutation DeleteColumn($board_id: ID!, $column_id: String!) {
            delete_column(board_id: $board_id, column_id: $column_id) {
                id
            }
        }
        """,
        
        "create_form": """
        mutation CreateForm($board_id: ID!, $name: String!, $settings: JSON) {
            create_form(
                board_id: $board_id,
                name: $name,
                settings: $settings
            ) {
                id
                name
                form_token
                board_id
                created_at
                settings
                questions
                logo_url
                cover_image_url
                submit_thanks_message
                is_active
            }
        }
        """,
        
        "create_webhook": """
        mutation CreateWebhook($board_id: ID!, $url: String!, $event: WebhookEventType!, $config: JSON) {
            create_webhook(
                board_id: $board_id,
                url: $url,
                event: $event,
                config: $config
            ) {
                id
                board_id
                url
                event
                config
                created_at
            }
        }
        """
    }
    
    # Column Types and their expected value formats
    COLUMN_TYPES = {
        "status": {
            "format": {"label": "string", "color": "string"},
            "example": {"label": "Working on it", "color": "#fdab3d"}
        },
        "people": {
            "format": {"personsAndTeams": [{"id": "int", "kind": "person"}]},
            "example": {"personsAndTeams": [{"id": 123456, "kind": "person"}]}
        },
        "date": {
            "format": {"date": "YYYY-MM-DD", "time": "HH:MM:SS"},
            "example": {"date": "2024-01-15", "time": "09:00:00"}
        },
        "numbers": {
            "format": "number",
            "example": 42.5
        },
        "text": {
            "format": "string",
            "example": "Sample text value"
        },
        "dropdown": {
            "format": {"labels": ["string"]},
            "example": {"labels": ["High Priority"]}
        },
        "timeline": {
            "format": {"from": "YYYY-MM-DD", "to": "YYYY-MM-DD"},
            "example": {"from": "2024-01-01", "to": "2024-01-31"}
        }
    }
    
    @classmethod
    def get_query(cls, query_name: str) -> str:
        """Get a GraphQL query template by name."""
        return cls.QUERIES.get(query_name, "")
    
    @classmethod
    def get_mutation(cls, mutation_name: str) -> str:
        """Get a GraphQL mutation template by name."""
        return cls.MUTATIONS.get(mutation_name, "")
    
    @classmethod
    def get_column_format(cls, column_type: str) -> Dict[str, Any]:
        """Get the expected format for a column type."""
        return cls.COLUMN_TYPES.get(column_type, {"format": "unknown"})
    
    @classmethod
    def validate_column_value(cls, column_type: str, value: Any) -> bool:
        """Validate a column value against its expected format."""
        column_info = cls.get_column_format(column_type)
        # Basic validation - can be extended with more sophisticated checks
        return value is not None
