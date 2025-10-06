"""
Monday.com data simulator for generating realistic training data.
Complete simulation matching the official Monday MCP functionality.
"""

import random
import numpy as np
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from faker import Faker
from .contracts import (
    MondayUser, MondayBoard, MondayGroup, MondayItem, MondayColumnValue,
    MondayTeam, MondayColumn, MondayUpdate, MondayAsset, MondayWorkspace,
    MondayForm, MondayWebhook, BoardKind, ItemState, ColumnType
)

fake = Faker()


class MondaySimulator:
    """
    Generates realistic Monday.com data for RL training.
    """
    
    def __init__(self, seed: Optional[int] = None):
        if seed:
            random.seed(seed)
            np.random.seed(seed)
            fake.seed_instance(seed)
        
        self.task_types = [
            "Bug Fix", "Feature Development", "Code Review", "Testing",
            "Documentation", "Research", "Meeting", "Planning"
        ]
        
        self.skill_sets = [
            ["frontend", "react", "javascript"],
            ["backend", "python", "django"],
            ["fullstack", "node.js", "mongodb"],
            ["devops", "docker", "kubernetes"],
            ["design", "ui/ux", "figma"],
            ["qa", "testing", "automation"],
            ["data", "analytics", "sql"],
            ["mobile", "react-native", "ios"]
        ]
        
        self.status_options = [
            {"label": "New", "color": "#c4c4c4"},
            {"label": "In Progress", "color": "#fdab3d"},
            {"label": "Review", "color": "#00c875"},
            {"label": "Done", "color": "#579bfc"},
            {"label": "Blocked", "color": "#e2445c"}
        ]
    
    def generate_users(self, count: int = 10) -> List[MondayUser]:
        """Generate realistic team members."""
        users = []
        
        for i in range(count):
            # Vary capacity based on role and seniority
            capacity = np.random.normal(7.5, 1.0)  # Average 7.5 hours/day
            capacity = max(4.0, min(9.0, capacity))  # Clamp between 4-9 hours
            
            # Assign skills
            skills = random.choice(self.skill_sets).copy()
            if random.random() < 0.3:  # 30% chance of additional skills
                additional_skills = random.sample(
                    [s for skill_set in self.skill_sets for s in skill_set if s not in skills], 
                    k=random.randint(1, 2)
                )
                skills.extend(additional_skills)
            
            user = MondayUser(
                id=i + 1,
                name=fake.name(),
                email=fake.email(),
                enabled=True,
                is_admin=i == 0,  # First user is admin
                is_guest=False,
                capacity_hours=round(capacity, 1),
                skills=skills,
                timezone=random.choice(["UTC", "America/New_York", "Europe/London", "Asia/Tokyo"])
            )
            users.append(user)
        
        return users
    
    def generate_boards(self, workspace_id: str, count: int = 5, 
                       users: Optional[List[MondayUser]] = None) -> List[MondayBoard]:
        """Generate realistic boards with groups and items."""
        if not users:
            users = self.generate_users()
        
        boards = []
        board_templates = [
            {
                "name": "Sprint Planning",
                "description": "Agile sprint management",
                "groups": ["Backlog", "Sprint", "In Progress", "Review", "Done"]
            },
            {
                "name": "Bug Tracking",
                "description": "Bug reports and fixes",
                "groups": ["New Bugs", "Investigating", "In Progress", "Testing", "Resolved"]
            },
            {
                "name": "Feature Development",
                "description": "New feature development",
                "groups": ["Ideas", "Planning", "Development", "Testing", "Released"]
            },
            {
                "name": "Marketing Campaign",
                "description": "Marketing activities and campaigns",
                "groups": ["Planning", "Content Creation", "Review", "Published", "Analytics"]
            },
            {
                "name": "Customer Support",
                "description": "Customer support tickets",
                "groups": ["New Tickets", "In Progress", "Waiting", "Resolved", "Closed"]
            }
        ]
        
        for i in range(min(count, len(board_templates))):
            template = board_templates[i]
            board_id = f"board_{i+1:03d}"
            
            # Create groups
            groups = []
            for j, group_name in enumerate(template["groups"]):
                group_id = f"group_{i+1}_{j+1}"
                group = MondayGroup(
                    id=group_id,
                    title=group_name,
                    color=random.choice(["#579bfc", "#00c875", "#fdab3d", "#e2445c", "#c4c4c4"]),
                    position=j,
                    items=self.generate_items(board_id, group_id, users, random.randint(3, 8))
                )
                groups.append(group)
            
            # Create board
            board = MondayBoard(
                id=board_id,
                name=template["name"],
                description=template["description"],
                workspace_id=workspace_id,
                created_at=fake.date_time_between(start_date="-30d", end_date="now"),
                groups=groups,
                owners=random.sample(users, k=min(2, len(users))),
                subscribers=users
            )
            boards.append(board)
        
        return boards
    
    def generate_items(self, board_id: str, group_id: str, 
                      users: List[MondayUser], count: int = 5) -> List[MondayItem]:
        """Generate realistic items (tasks) for a group."""
        items = []
        
        for i in range(count):
            # Generate task name based on type
            task_type = random.choice(self.task_types)
            if task_type == "Bug Fix":
                name = f"Fix {fake.word()} {fake.word()} issue"
            elif task_type == "Feature Development":
                name = f"Implement {fake.word()} {fake.word()} feature"
            elif task_type == "Code Review":
                name = f"Review {fake.word()} implementation"
            elif task_type == "Testing":
                name = f"Test {fake.word()} functionality"
            else:
                name = f"{task_type}: {fake.sentence(nb_words=4)}"
            
            # Generate complexity score (1-10)
            complexity = np.random.lognormal(mean=1.0, sigma=0.5)
            complexity = max(1.0, min(10.0, complexity))
            
            # Generate column values
            column_values = []
            
            # Status column
            status = random.choice(self.status_options)
            column_values.append(MondayColumnValue(
                id="status",
                title="Status",
                text=status["label"],
                value=status,
                type="status"
            ))
            
            # People (assignee) column
            if random.random() < 0.8:  # 80% chance of being assigned
                assignee = random.choice(users)
                column_values.append(MondayColumnValue(
                    id="people",
                    title="Person",
                    text=assignee.name,
                    value={"personsAndTeams": [{"id": assignee.id, "kind": "person"}]},
                    type="people"
                ))
            
            # Due date column
            if random.random() < 0.7:  # 70% chance of having due date
                due_date = fake.date_between(start_date="today", end_date="+30d")
                column_values.append(MondayColumnValue(
                    id="date",
                    title="Due Date",
                    text=due_date.strftime("%Y-%m-%d"),
                    value={"date": due_date.strftime("%Y-%m-%d")},
                    type="date"
                ))
            
            # Priority column
            priority_options = ["Low", "Medium", "High", "Critical"]
            priority = random.choice(priority_options)
            column_values.append(MondayColumnValue(
                id="priority",
                title="Priority",
                text=priority,
                value={"labels": [priority]},
                type="dropdown"
            ))
            
            # Complexity/Effort column
            column_values.append(MondayColumnValue(
                id="numbers",
                title="Story Points",
                text=str(int(complexity)),
                value=int(complexity),
                type="numbers"
            ))
            
            # Generate dependencies (10% chance)
            dependencies = []
            if random.random() < 0.1 and items:  # Can only depend on previous items
                dep_count = random.randint(1, min(2, len(items)))
                dependencies = [random.choice(items).id for _ in range(dep_count)]
            
            item = MondayItem(
                id=f"item_{board_id}_{group_id}_{i+1}",
                name=name,
                created_at=fake.date_time_between(start_date="-7d", end_date="now"),
                group_id=group_id,
                board_id=board_id,
                column_values=column_values,
                complexity_score=round(complexity, 1),
                dependencies=dependencies
            )
            items.append(item)
        
        return items
    
    def generate_realistic_scenario(self, num_users: int = 8, num_boards: int = 3) -> Dict[str, Any]:
        """Generate a complete realistic Monday.com scenario for training."""
        # Generate users
        users = self.generate_users(num_users)
        
        # Generate workspace
        workspace_id = "ws_simulation"
        
        # Generate boards
        boards = self.generate_boards(workspace_id, num_boards, users)
        
        # Calculate team metrics
        total_items = sum(len(group.items) for board in boards for group in board.groups)
        avg_complexity = np.mean([
            item.complexity_score 
            for board in boards 
            for group in board.groups 
            for item in group.items
        ])
        
        # Calculate workload distribution
        user_workloads = {}
        for user in users:
            workload = 0.0
            for board in boards:
                for group in board.groups:
                    for item in group.items:
                        for cv in item.column_values:
                            if (cv.id == "people" and 
                                isinstance(cv.value, dict) and 
                                cv.value.get("personsAndTeams")):
                                person_data = cv.value["personsAndTeams"][0]
                                if person_data.get("id") == user.id:
                                    workload += item.complexity_score
            user_workloads[user.id] = workload / user.capacity_hours
        
        return {
            "users": users,
            "boards": boards,
            "workspace_id": workspace_id,
            "metrics": {
                "total_items": total_items,
                "avg_complexity": round(avg_complexity, 2),
                "user_workloads": user_workloads,
                "workload_variance": np.var(list(user_workloads.values())),
                "max_workload": max(user_workloads.values()) if user_workloads else 0,
                "min_workload": min(user_workloads.values()) if user_workloads else 0
            }
        }
    
    def simulate_time_progression(self, boards: List[MondayBoard], days: int = 7) -> List[MondayBoard]:
        """Simulate the progression of work over time."""
        updated_boards = []
        
        for board in boards:
            updated_groups = []
            for group in board.groups:
                updated_items = []
                for item in group.items:
                    # Simulate work progression
                    current_status = None
                    for cv in item.column_values:
                        if cv.id == "status":
                            current_status = cv.text
                            break
                    
                    # Progress items based on complexity and time
                    if current_status in ["New", "In Progress"]:
                        progress_probability = min(0.8, days * 0.1 / item.complexity_score)
                        if random.random() < progress_probability:
                            # Move to next status
                            if current_status == "New":
                                new_status = {"label": "In Progress", "color": "#fdab3d"}
                            else:
                                new_status = {"label": "Review", "color": "#00c875"}
                            
                            # Update status column
                            for cv in item.column_values:
                                if cv.id == "status":
                                    cv.text = new_status["label"]
                                    cv.value = new_status
                                    break
                            
                            item.updated_at = datetime.now()
                    
                    updated_items.append(item)
                
                group.items = updated_items
                updated_groups.append(group)
            
            board.groups = updated_groups
            updated_boards.append(board)
        
        return updated_boards
    
    def generate_curriculum_scenarios(self, difficulty_levels: int = 5) -> List[Dict[str, Any]]:
        """Generate scenarios of increasing difficulty for curriculum learning."""
        scenarios = []
        
        for level in range(1, difficulty_levels + 1):
            # Scale complexity with level
            num_users = min(3 + level, 10)
            num_boards = min(1 + level // 2, 5)
            
            scenario = self.generate_realistic_scenario(num_users, num_boards)
            scenario["difficulty_level"] = level
            scenario["curriculum_metrics"] = {
                "num_users": num_users,
                "num_boards": num_boards,
                "total_complexity": sum(
                    item.complexity_score 
                    for board in scenario["boards"] 
                    for group in board.groups 
                    for item in group.items
                ),
                "dependency_ratio": sum(
                    len(item.dependencies) 
                    for board in scenario["boards"] 
                    for group in board.groups 
                    for item in group.items
                ) / scenario["metrics"]["total_items"]
            }
            
            scenarios.append(scenario)
        
        return scenarios
    
    def generate_teams(self, users: List[MondayUser], count: int = 3) -> List[MondayTeam]:
        """Generate realistic teams with users."""
        teams = []
        team_names = [
            "Development Team", "Design Team", "QA Team", "DevOps Team",
            "Product Team", "Marketing Team", "Sales Team", "Support Team"
        ]
        
        for i in range(count):
            team_size = random.randint(2, min(6, len(users)))
            team_users = random.sample(users, k=team_size)
            
            team = MondayTeam(
                id=i + 1,
                name=random.choice(team_names),
                picture_url=f"https://example.com/team_{i+1}.jpg",
                users=team_users
            )
            teams.append(team)
        
        return teams
    
    def generate_columns(self, board_type: str = "general") -> List[MondayColumn]:
        """Generate realistic columns for a board."""
        columns = []
        
        # Standard columns for all boards
        standard_columns = [
            {"id": "name", "title": "Name", "type": ColumnType.TEXT},
            {"id": "status", "title": "Status", "type": ColumnType.STATUS},
            {"id": "person", "title": "Person", "type": ColumnType.PEOPLE},
            {"id": "date", "title": "Due Date", "type": ColumnType.DATE},
            {"id": "priority", "title": "Priority", "type": ColumnType.DROPDOWN},
        ]
        
        # Board-specific columns
        if board_type == "development":
            specific_columns = [
                {"id": "story_points", "title": "Story Points", "type": ColumnType.NUMBERS},
                {"id": "sprint", "title": "Sprint", "type": ColumnType.DROPDOWN},
                {"id": "bug_severity", "title": "Severity", "type": ColumnType.DROPDOWN},
                {"id": "timeline", "title": "Timeline", "type": ColumnType.TIMELINE},
            ]
        elif board_type == "marketing":
            specific_columns = [
                {"id": "budget", "title": "Budget", "type": ColumnType.NUMBERS},
                {"id": "campaign_type", "title": "Campaign Type", "type": ColumnType.DROPDOWN},
                {"id": "target_audience", "title": "Target Audience", "type": ColumnType.TEXT},
                {"id": "roi", "title": "ROI", "type": ColumnType.NUMBERS},
            ]
        else:
            specific_columns = [
                {"id": "progress", "title": "Progress", "type": ColumnType.PROGRESS},
                {"id": "notes", "title": "Notes", "type": ColumnType.TEXT},
                {"id": "files", "title": "Files", "type": ColumnType.FILE},
            ]
        
        all_columns = standard_columns + specific_columns
        
        for i, col_data in enumerate(all_columns):
            column = MondayColumn(
                id=col_data["id"],
                title=col_data["title"],
                type=col_data["type"],
                description=f"Column for {col_data['title'].lower()}",
                width=random.randint(120, 200),
                archived=False
            )
            columns.append(column)
        
        return columns
    
    def generate_updates(self, item_id: str, users: List[MondayUser], count: int = 3) -> List[MondayUpdate]:
        """Generate realistic updates/comments for an item."""
        updates = []
        
        update_templates = [
            "Started working on this task",
            "Made good progress today, should be done by tomorrow",
            "Encountered some issues with {}, investigating",
            "Completed the initial implementation, ready for review",
            "Fixed the bug, testing now",
            "Added documentation and unit tests",
            "Deployed to staging environment",
            "Ready for production deployment"
        ]
        
        for i in range(count):
            creator = random.choice(users)
            body = random.choice(update_templates).format(fake.word())
            
            # Add some realistic details
            if random.random() < 0.3:
                body += f"\n\nAdditional notes: {fake.sentence()}"
            
            update = MondayUpdate(
                id=f"update_{item_id}_{i+1}",
                body=body,
                created_at=fake.date_time_between(start_date="-7d", end_date="now"),
                creator_id=creator.id,
                item_id=item_id,
                replies=[],
                assets=[]
            )
            
            # Generate replies (20% chance)
            if random.random() < 0.2:
                reply_creator = random.choice([u for u in users if u.id != creator.id])
                reply = MondayUpdate(
                    id=f"reply_{update.id}_1",
                    body=f"Thanks for the update! {fake.sentence()}",
                    created_at=fake.date_time_between(start_date=update.created_at, end_date="now"),
                    creator_id=reply_creator.id,
                    item_id=item_id,
                    replies=[],
                    assets=[]
                )
                update.replies.append(reply)
            
            updates.append(update)
        
        return updates
    
    def generate_assets(self, users: List[MondayUser], count: int = 2) -> List[MondayAsset]:
        """Generate realistic file assets."""
        assets = []
        
        file_types = [
            {"name": "requirements.pdf", "ext": "pdf", "size": 245760},
            {"name": "design_mockup.png", "ext": "png", "size": 1024000},
            {"name": "technical_spec.docx", "ext": "docx", "size": 512000},
            {"name": "test_results.xlsx", "ext": "xlsx", "size": 128000},
            {"name": "screenshot.jpg", "ext": "jpg", "size": 756000},
            {"name": "code_review.txt", "ext": "txt", "size": 4096},
        ]
        
        for i in range(count):
            file_info = random.choice(file_types)
            uploader = random.choice(users)
            
            asset = MondayAsset(
                id=f"asset_{i+1}_{uuid.uuid4().hex[:8]}",
                name=file_info["name"],
                url=f"https://files.monday.com/{uuid.uuid4().hex}/{file_info['name']}",
                file_extension=file_info["ext"],
                file_size=file_info["size"],
                created_at=fake.date_time_between(start_date="-30d", end_date="now"),
                uploaded_by=uploader
            )
            assets.append(asset)
        
        return assets
    
    def generate_forms(self, board_id: str, count: int = 2) -> List[MondayForm]:
        """Generate realistic WorkForms."""
        forms = []
        
        form_templates = [
            {
                "name": "Bug Report Form",
                "questions": [
                    {"id": "bug_title", "title": "Bug Title", "type": "text", "required": True},
                    {"id": "description", "title": "Description", "type": "long_text", "required": True},
                    {"id": "severity", "title": "Severity", "type": "dropdown", "options": ["Low", "Medium", "High", "Critical"]},
                    {"id": "steps", "title": "Steps to Reproduce", "type": "long_text", "required": False},
                ]
            },
            {
                "name": "Feature Request Form",
                "questions": [
                    {"id": "feature_title", "title": "Feature Title", "type": "text", "required": True},
                    {"id": "description", "title": "Description", "type": "long_text", "required": True},
                    {"id": "priority", "title": "Priority", "type": "dropdown", "options": ["Low", "Medium", "High"]},
                    {"id": "use_case", "title": "Use Case", "type": "long_text", "required": False},
                ]
            },
            {
                "name": "Customer Feedback Form",
                "questions": [
                    {"id": "customer_name", "title": "Customer Name", "type": "text", "required": True},
                    {"id": "feedback", "title": "Feedback", "type": "long_text", "required": True},
                    {"id": "rating", "title": "Rating", "type": "rating", "required": False},
                    {"id": "contact_email", "title": "Contact Email", "type": "email", "required": False},
                ]
            }
        ]
        
        for i in range(min(count, len(form_templates))):
            template = form_templates[i]
            
            form = MondayForm(
                id=f"form_{board_id}_{i+1}",
                name=template["name"],
                form_token=uuid.uuid4().hex,
                board_id=board_id,
                created_at=fake.date_time_between(start_date="-30d", end_date="now"),
                settings={
                    "allow_multiple_submissions": True,
                    "show_monday_branding": False,
                    "collect_email": True
                },
                questions=template["questions"],
                logo_url=f"https://example.com/logo_{i+1}.png",
                cover_image_url=f"https://example.com/cover_{i+1}.jpg",
                submit_thanks_message=f"Thank you for submitting the {template['name'].lower()}!",
                is_active=True
            )
            forms.append(form)
        
        return forms
    
    def generate_webhooks(self, board_id: str, count: int = 2) -> List[MondayWebhook]:
        """Generate realistic webhooks."""
        webhooks = []
        
        webhook_events = [
            "create_item", "change_column_value", "change_status",
            "create_update", "delete_item", "archive_item"
        ]
        
        for i in range(count):
            webhook = MondayWebhook(
                id=f"webhook_{board_id}_{i+1}",
                board_id=board_id,
                url=f"https://api.example.com/webhooks/monday/{uuid.uuid4().hex}",
                event=random.choice(webhook_events),
                config={
                    "includeColumnValues": True,
                    "includeUpdates": False,
                    "secret": uuid.uuid4().hex[:16]
                },
                created_at=fake.date_time_between(start_date="-30d", end_date="now")
            )
            webhooks.append(webhook)
        
        return webhooks
    
    def generate_complete_workspace(self, workspace_name: str = "Simulation Workspace") -> MondayWorkspace:
        """Generate a complete workspace with all entities."""
        # Generate users and teams
        users = self.generate_users(12)
        teams = self.generate_teams(users, 4)
        
        # Generate boards with enhanced data
        boards = []
        board_types = ["development", "marketing", "general"]
        
        for i in range(5):
            board_type = random.choice(board_types)
            board_id = f"board_{i+1:03d}"
            
            # Create columns
            columns = self.generate_columns(board_type)
            
            # Create groups with enhanced items
            groups = []
            group_names = ["To Do", "In Progress", "Review", "Done", "Archived"]
            
            for j, group_name in enumerate(group_names):
                group_id = f"group_{i+1}_{j+1}"
                
                # Generate items with updates and assets
                items = []
                for k in range(random.randint(2, 6)):
                    item_id = f"item_{board_id}_{group_id}_{k+1}"
                    
                    # Generate enhanced column values
                    column_values = self._generate_enhanced_column_values(columns, users)
                    
                    # Generate updates and assets
                    updates = self.generate_updates(item_id, users, random.randint(1, 4))
                    assets = self.generate_assets(users, random.randint(0, 3))
                    
                    item = MondayItem(
                        id=item_id,
                        name=fake.sentence(nb_words=4),
                        state=ItemState.ACTIVE,
                        created_at=fake.date_time_between(start_date="-30d", end_date="now"),
                        creator_id=random.choice(users).id,
                        group_id=group_id,
                        board_id=board_id,
                        column_values=column_values,
                        updates=updates,
                        assets=assets,
                        subscribers=random.sample(users, k=random.randint(1, 4)),
                        complexity_score=random.uniform(1.0, 10.0),
                        dependencies=[],
                        estimated_hours=random.uniform(1.0, 40.0)
                    )
                    items.append(item)
                
                group = MondayGroup(
                    id=group_id,
                    title=group_name,
                    color=random.choice(["#579bfc", "#00c875", "#fdab3d", "#e2445c", "#c4c4c4"]),
                    position=j,
                    items=items
                )
                groups.append(group)
            
            # Generate forms and webhooks
            forms = self.generate_forms(board_id, random.randint(1, 3))
            webhooks = self.generate_webhooks(board_id, random.randint(1, 2))
            
            board = MondayBoard(
                id=board_id,
                name=fake.company() + " " + random.choice(["Project", "Board", "Workspace"]),
                description=fake.text(max_nb_chars=200),
                state="active",
                board_kind=random.choice([BoardKind.PUBLIC, BoardKind.PRIVATE]),
                workspace_id=f"ws_{workspace_name.lower().replace(' ', '_')}",
                created_at=fake.date_time_between(start_date="-90d", end_date="-30d"),
                groups=groups,
                columns=columns,
                owners=random.sample(users, k=random.randint(1, 3)),
                subscribers=users,
                tags=[
                    {"id": f"tag_{i+1}_1", "name": random.choice(["urgent", "feature", "bug", "enhancement"]), "color": "#ff6b6b"},
                    {"id": f"tag_{i+1}_2", "name": random.choice(["frontend", "backend", "design", "testing"]), "color": "#4ecdc4"}
                ],
                permissions="everyone"
            )
            boards.append(board)
        
        # Create workspace
        workspace = MondayWorkspace(
            id=f"ws_{workspace_name.lower().replace(' ', '_')}",
            name=workspace_name,
            kind="open",
            description=f"Simulation workspace for {workspace_name}",
            created_at=fake.date_time_between(start_date="-180d", end_date="-90d"),
            boards=boards,
            users=users,
            teams=teams,
            settings={
                "timezone": "UTC",
                "locale": "en_US",
                "date_format": "MM/DD/YYYY",
                "time_format": "12h"
            }
        )
        
        return workspace
    
    def _generate_enhanced_column_values(self, columns: List[MondayColumn], users: List[MondayUser]) -> List[MondayColumnValue]:
        """Generate realistic column values for all column types."""
        column_values = []
        
        for column in columns:
            value = None
            text = None
            
            if column.type == ColumnType.STATUS:
                status = random.choice(self.status_options)
                value = status
                text = status["label"]
            
            elif column.type == ColumnType.PEOPLE:
                if random.random() < 0.8:  # 80% chance of assignment
                    assignee = random.choice(users)
                    value = {"personsAndTeams": [{"id": assignee.id, "kind": "person"}]}
                    text = assignee.name
            
            elif column.type == ColumnType.DATE:
                if random.random() < 0.7:  # 70% chance of having date
                    date = fake.date_between(start_date="today", end_date="+60d")
                    value = {"date": date.strftime("%Y-%m-%d")}
                    text = date.strftime("%Y-%m-%d")
            
            elif column.type == ColumnType.NUMBERS:
                num_value = random.randint(1, 100)
                value = num_value
                text = str(num_value)
            
            elif column.type == ColumnType.TEXT:
                text_value = fake.sentence(nb_words=random.randint(2, 8))
                value = text_value
                text = text_value
            
            elif column.type == ColumnType.DROPDOWN:
                if column.id == "priority":
                    options = ["Low", "Medium", "High", "Critical"]
                elif column.id == "sprint":
                    options = ["Sprint 1", "Sprint 2", "Sprint 3", "Backlog"]
                else:
                    options = ["Option A", "Option B", "Option C"]
                
                selected = random.choice(options)
                value = {"labels": [selected]}
                text = selected
            
            elif column.type == ColumnType.TIMELINE:
                start_date = fake.date_between(start_date="today", end_date="+30d")
                end_date = fake.date_between(start_date=start_date, end_date=start_date + timedelta(days=30))
                value = {
                    "from": start_date.strftime("%Y-%m-%d"),
                    "to": end_date.strftime("%Y-%m-%d")
                }
                text = f"{start_date.strftime('%Y-%m-%d')} - {end_date.strftime('%Y-%m-%d')}"
            
            elif column.type == ColumnType.PROGRESS:
                progress = random.randint(0, 100)
                value = progress
                text = f"{progress}%"
            
            # Add column value if we have data
            if value is not None or text is not None:
                column_value = MondayColumnValue(
                    id=column.id,
                    title=column.title,
                    text=text,
                    value=value,
                    type=column.type,
                    additional_info=None
                )
                column_values.append(column_value)
        
        return column_values
