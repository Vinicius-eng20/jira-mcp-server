"""
Jira MCP Server - Full Jira API coverage via MCP protocol
Compatible with Claude Code (Codex) and any MCP client.

Setup:
  pip install mcp httpx

Run:
  python server.py

Environment variables (or .env):
  JIRA_BASE_URL=https://vinisilva5416.atlassian.net
  JIRA_EMAIL=your@email.com
  JIRA_API_TOKEN=your_api_token_here
"""

import os
import json
import base64
import httpx
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

# ─── Config ────────────────────────────────────────────────────────────────────

BASE_URL   = os.environ.get("JIRA_BASE_URL",   "https://vinisilva5416.atlassian.net")
EMAIL      = os.environ.get("JIRA_EMAIL",      "")
API_TOKEN  = os.environ.get("JIRA_API_TOKEN",  "")

def _auth_header() -> str:
    creds = f"{EMAIL}:{API_TOKEN}"
    return "Basic " + base64.b64encode(creds.encode()).decode()

def _headers() -> dict:
    return {
        "Authorization": _auth_header(),
        "Content-Type":  "application/json",
        "Accept":        "application/json",
    }

async def jira_request(
    method: str,
    path: str,
    params: dict | None = None,
    body: dict | None = None,
) -> Any:
    url = BASE_URL.rstrip("/") + path
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.request(
            method,
            url,
            headers=_headers(),
            params=params,
            json=body,
        )
        resp.raise_for_status()
        if resp.content:
            return resp.json()
        return {"status": resp.status_code, "ok": True}


# ─── MCP Server ────────────────────────────────────────────────────────────────

app = Server("jira-mcp")

# ── Tool definitions ──────────────────────────────────────────────────────────

TOOLS = [
    # ── Issues ──────────────────────────────────────────────────────────────
    types.Tool(
        name="jira_get_issue",
        description="Get full details of a Jira issue by key (e.g. HAC-1).",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key": {"type": "string", "description": "Issue key, e.g. HAC-1"},
                "fields":    {"type": "string", "description": "Comma-separated fields to return (optional)"},
                "expand":    {"type": "string", "description": "Expand options, e.g. renderedFields,changelog"},
            },
            "required": ["issue_key"],
        },
    ),
    types.Tool(
        name="jira_create_issue",
        description="Create a new Jira issue.",
        inputSchema={
            "type": "object",
            "properties": {
                "project_key":   {"type": "string", "description": "Project key, e.g. HAC"},
                "summary":       {"type": "string"},
                "issue_type":    {"type": "string", "description": "Story, Task, Bug, Epic, Subtask…"},
                "description":   {"type": "string", "description": "Plain-text description"},
                "assignee_id":   {"type": "string", "description": "Atlassian account ID of assignee"},
                "priority":      {"type": "string", "description": "Highest, High, Medium, Low, Lowest"},
                "labels":        {"type": "array",  "items": {"type": "string"}},
                "parent_key":    {"type": "string", "description": "Parent issue key for subtasks/child stories"},
                "story_points":  {"type": "number", "description": "Story points (customfield_10016)"},
                "sprint_id":     {"type": "number", "description": "Sprint ID (customfield_10020)"},
                "extra_fields":  {"type": "object", "description": "Any extra fields as raw JSON"},
            },
            "required": ["project_key", "summary", "issue_type"],
        },
    ),
    types.Tool(
        name="jira_update_issue",
        description="Update fields of an existing Jira issue.",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key":    {"type": "string"},
                "summary":      {"type": "string"},
                "description":  {"type": "string"},
                "assignee_id":  {"type": "string"},
                "priority":     {"type": "string"},
                "labels":       {"type": "array", "items": {"type": "string"}},
                "story_points": {"type": "number"},
                "sprint_id":    {"type": "number"},
                "extra_fields": {"type": "object"},
            },
            "required": ["issue_key"],
        },
    ),
    types.Tool(
        name="jira_delete_issue",
        description="Delete a Jira issue.",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key":       {"type": "string"},
                "delete_subtasks": {"type": "boolean", "default": False},
            },
            "required": ["issue_key"],
        },
    ),
    types.Tool(
        name="jira_transition_issue",
        description="Transition a Jira issue to a new status (e.g. In Progress, Done).",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key":     {"type": "string"},
                "transition_id": {"type": "string", "description": "Transition ID (use jira_get_transitions to list them)"},
            },
            "required": ["issue_key", "transition_id"],
        },
    ),
    types.Tool(
        name="jira_get_transitions",
        description="List available workflow transitions for an issue.",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key": {"type": "string"},
            },
            "required": ["issue_key"],
        },
    ),
    types.Tool(
        name="jira_assign_issue",
        description="Assign an issue to a user by accountId.",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key":  {"type": "string"},
                "account_id": {"type": "string", "description": "Atlassian accountId, or null to unassign"},
            },
            "required": ["issue_key"],
        },
    ),
    # ── JQL Search ──────────────────────────────────────────────────────────
    types.Tool(
        name="jira_search_issues",
        description="Search Jira issues using JQL.",
        inputSchema={
            "type": "object",
            "properties": {
                "jql":        {"type": "string", "description": "JQL query, e.g. project=HAC AND status='In Progress'"},
                "max_results":{"type": "integer", "default": 50},
                "start_at":   {"type": "integer", "default": 0},
                "fields":     {"type": "string", "description": "Comma-separated fields to return"},
            },
            "required": ["jql"],
        },
    ),
    # ── Comments ────────────────────────────────────────────────────────────
    types.Tool(
        name="jira_get_comments",
        description="Get all comments for a Jira issue.",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key":   {"type": "string"},
                "max_results": {"type": "integer", "default": 100},
                "start_at":    {"type": "integer", "default": 0},
            },
            "required": ["issue_key"],
        },
    ),
    types.Tool(
        name="jira_add_comment",
        description="Add a comment to a Jira issue.",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key": {"type": "string"},
                "body":      {"type": "string", "description": "Comment text (plain text)"},
            },
            "required": ["issue_key", "body"],
        },
    ),
    types.Tool(
        name="jira_update_comment",
        description="Update an existing comment.",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key":  {"type": "string"},
                "comment_id": {"type": "string"},
                "body":       {"type": "string"},
            },
            "required": ["issue_key", "comment_id", "body"],
        },
    ),
    types.Tool(
        name="jira_delete_comment",
        description="Delete a comment from an issue.",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key":  {"type": "string"},
                "comment_id": {"type": "string"},
            },
            "required": ["issue_key", "comment_id"],
        },
    ),
    # ── Attachments ─────────────────────────────────────────────────────────
    types.Tool(
        name="jira_get_attachments",
        description="List all attachments for an issue.",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key": {"type": "string"},
            },
            "required": ["issue_key"],
        },
    ),
    types.Tool(
        name="jira_delete_attachment",
        description="Delete an attachment by ID.",
        inputSchema={
            "type": "object",
            "properties": {
                "attachment_id": {"type": "string"},
            },
            "required": ["attachment_id"],
        },
    ),
    # ── Worklogs ────────────────────────────────────────────────────────────
    types.Tool(
        name="jira_get_worklogs",
        description="Get worklogs for an issue.",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key": {"type": "string"},
            },
            "required": ["issue_key"],
        },
    ),
    types.Tool(
        name="jira_add_worklog",
        description="Log work time on an issue.",
        inputSchema={
            "type": "object",
            "properties": {
                "issue_key":        {"type": "string"},
                "time_spent":       {"type": "string", "description": "e.g. '2h 30m'"},
                "comment":          {"type": "string"},
                "started":          {"type": "string", "description": "ISO 8601 datetime, e.g. 2024-01-15T10:00:00.000+0000"},
            },
            "required": ["issue_key", "time_spent"],
        },
    ),
    # ── Sprints (Agile) ──────────────────────────────────────────────────────
    types.Tool(
        name="jira_get_board_sprints",
        description="Get all sprints for a board.",
        inputSchema={
            "type": "object",
            "properties": {
                "board_id": {"type": "integer", "description": "Board ID (e.g. 3 for HAC board)"},
                "state":    {"type": "string", "description": "future, active, or closed (optional)"},
            },
            "required": ["board_id"],
        },
    ),
    types.Tool(
        name="jira_get_sprint_issues",
        description="Get all issues in a specific sprint.",
        inputSchema={
            "type": "object",
            "properties": {
                "sprint_id":   {"type": "integer"},
                "max_results": {"type": "integer", "default": 100},
            },
            "required": ["sprint_id"],
        },
    ),
    types.Tool(
        name="jira_create_sprint",
        description="Create a new sprint on a board.",
        inputSchema={
            "type": "object",
            "properties": {
                "board_id":    {"type": "integer"},
                "name":        {"type": "string"},
                "start_date":  {"type": "string", "description": "ISO 8601 date"},
                "end_date":    {"type": "string"},
                "goal":        {"type": "string"},
            },
            "required": ["board_id", "name"],
        },
    ),
    types.Tool(
        name="jira_update_sprint",
        description="Update sprint name, dates, goal, or state.",
        inputSchema={
            "type": "object",
            "properties": {
                "sprint_id": {"type": "integer"},
                "name":      {"type": "string"},
                "state":     {"type": "string", "description": "future, active, closed"},
                "start_date":{"type": "string"},
                "end_date":  {"type": "string"},
                "goal":      {"type": "string"},
            },
            "required": ["sprint_id"],
        },
    ),
    types.Tool(
        name="jira_move_issues_to_sprint",
        description="Move one or more issues into a sprint.",
        inputSchema={
            "type": "object",
            "properties": {
                "sprint_id":  {"type": "integer"},
                "issue_keys": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["sprint_id", "issue_keys"],
        },
    ),
    # ── Board ────────────────────────────────────────────────────────────────
    types.Tool(
        name="jira_get_board",
        description="Get details of a Jira board.",
        inputSchema={
            "type": "object",
            "properties": {
                "board_id": {"type": "integer"},
            },
            "required": ["board_id"],
        },
    ),
    types.Tool(
        name="jira_get_board_backlog",
        description="Get issues in the board backlog.",
        inputSchema={
            "type": "object",
            "properties": {
                "board_id":   {"type": "integer"},
                "max_results":{"type": "integer", "default": 100},
                "jql":        {"type": "string"},
            },
            "required": ["board_id"],
        },
    ),
    # ── Projects ─────────────────────────────────────────────────────────────
    types.Tool(
        name="jira_get_project",
        description="Get project details.",
        inputSchema={
            "type": "object",
            "properties": {
                "project_key": {"type": "string"},
            },
            "required": ["project_key"],
        },
    ),
    types.Tool(
        name="jira_list_projects",
        description="List all accessible Jira projects.",
        inputSchema={
            "type": "object",
            "properties": {
                "max_results": {"type": "integer", "default": 50},
            },
        },
    ),
    types.Tool(
        name="jira_get_project_components",
        description="Get components of a project.",
        inputSchema={
            "type": "object",
            "properties": {
                "project_key": {"type": "string"},
            },
            "required": ["project_key"],
        },
    ),
    types.Tool(
        name="jira_get_project_versions",
        description="Get versions (releases) of a project.",
        inputSchema={
            "type": "object",
            "properties": {
                "project_key": {"type": "string"},
            },
            "required": ["project_key"],
        },
    ),
    # ── Users ────────────────────────────────────────────────────────────────
    types.Tool(
        name="jira_get_current_user",
        description="Get the authenticated user's profile.",
        inputSchema={"type": "object", "properties": {}},
    ),
    types.Tool(
        name="jira_search_users",
        description="Search for Jira users by name or email.",
        inputSchema={
            "type": "object",
            "properties": {
                "query":       {"type": "string"},
                "max_results": {"type": "integer", "default": 20},
            },
            "required": ["query"],
        },
    ),
    types.Tool(
        name="jira_get_assignable_users",
        description="Get users assignable to a project or issue.",
        inputSchema={
            "type": "object",
            "properties": {
                "project_key": {"type": "string"},
                "issue_key":   {"type": "string"},
            },
        },
    ),
    # ── Labels / Fields ──────────────────────────────────────────────────────
    types.Tool(
        name="jira_get_fields",
        description="Get all available Jira fields (including custom fields).",
        inputSchema={"type": "object", "properties": {}},
    ),
    types.Tool(
        name="jira_get_issue_types",
        description="Get issue types for a project.",
        inputSchema={
            "type": "object",
            "properties": {
                "project_key": {"type": "string"},
            },
            "required": ["project_key"],
        },
    ),
    # ── Issue Links ──────────────────────────────────────────────────────────
    types.Tool(
        name="jira_link_issues",
        description="Create a link between two issues (e.g. blocks, duplicates, relates to).",
        inputSchema={
            "type": "object",
            "properties": {
                "inward_issue_key":  {"type": "string"},
                "outward_issue_key": {"type": "string"},
                "link_type":         {"type": "string", "description": "e.g. Blocks, Duplicate, Relates"},
                "comment":           {"type": "string"},
            },
            "required": ["inward_issue_key", "outward_issue_key", "link_type"],
        },
    ),
    types.Tool(
        name="jira_get_link_types",
        description="List all available issue link types.",
        inputSchema={"type": "object", "properties": {}},
    ),
    # ── Epics ────────────────────────────────────────────────────────────────
    types.Tool(
        name="jira_get_board_epics",
        description="Get all epics on a board.",
        inputSchema={
            "type": "object",
            "properties": {
                "board_id":   {"type": "integer"},
                "done":       {"type": "boolean", "description": "Include done epics"},
                "max_results":{"type": "integer", "default": 50},
            },
            "required": ["board_id"],
        },
    ),
    types.Tool(
        name="jira_get_epic_issues",
        description="Get issues belonging to an epic.",
        inputSchema={
            "type": "object",
            "properties": {
                "epic_key":    {"type": "string"},
                "max_results": {"type": "integer", "default": 100},
            },
            "required": ["epic_key"],
        },
    ),
]


# ── Tool list handler ────────────────────────────────────────────────────────

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return TOOLS


# ── Tool call handler ─────────────────────────────────────────────────────────

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    try:
        result = await _dispatch(name, arguments)
        return [types.TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
    except httpx.HTTPStatusError as e:
        error_body = e.response.text
        return [types.TextContent(type="text", text=f"HTTP Error {e.response.status_code}: {error_body}")]
    except Exception as e:
        return [types.TextContent(type="text", text=f"Error: {str(e)}")]


async def _dispatch(name: str, args: dict) -> Any:
    # ── Issues ────────────────────────────────────────────────────────────────
    if name == "jira_get_issue":
        params = {}
        if args.get("fields"): params["fields"] = args["fields"]
        if args.get("expand"):  params["expand"]  = args["expand"]
        return await jira_request("GET", f"/rest/api/3/issue/{args['issue_key']}", params=params or None)

    if name == "jira_create_issue":
        fields: dict = {
            "project":   {"key": args["project_key"]},
            "summary":   args["summary"],
            "issuetype": {"name": args["issue_type"]},
        }
        if args.get("description"):
            fields["description"] = _adf_text(args["description"])
        if args.get("assignee_id"):
            fields["assignee"] = {"id": args["assignee_id"]}
        if args.get("priority"):
            fields["priority"] = {"name": args["priority"]}
        if args.get("labels"):
            fields["labels"] = args["labels"]
        if args.get("parent_key"):
            fields["parent"] = {"key": args["parent_key"]}
        if args.get("story_points") is not None:
            fields["customfield_10016"] = args["story_points"]
        if args.get("sprint_id") is not None:
            fields["customfield_10020"] = {"id": args["sprint_id"]}
        if args.get("extra_fields"):
            fields.update(args["extra_fields"])
        return await jira_request("POST", "/rest/api/3/issue", body={"fields": fields})

    if name == "jira_update_issue":
        fields: dict = {}
        if args.get("summary"):      fields["summary"]   = args["summary"]
        if args.get("description"):  fields["description"] = _adf_text(args["description"])
        if args.get("assignee_id"):  fields["assignee"]  = {"id": args["assignee_id"]}
        if args.get("priority"):     fields["priority"]  = {"name": args["priority"]}
        if args.get("labels"):       fields["labels"]    = args["labels"]
        if args.get("story_points") is not None:
            fields["customfield_10016"] = args["story_points"]
        if args.get("sprint_id") is not None:
            fields["customfield_10020"] = {"id": args["sprint_id"]}
        if args.get("extra_fields"):
            fields.update(args["extra_fields"])
        return await jira_request("PUT", f"/rest/api/3/issue/{args['issue_key']}", body={"fields": fields})

    if name == "jira_delete_issue":
        params = {"deleteSubtasks": str(args.get("delete_subtasks", False)).lower()}
        return await jira_request("DELETE", f"/rest/api/3/issue/{args['issue_key']}", params=params)

    if name == "jira_transition_issue":
        return await jira_request(
            "POST",
            f"/rest/api/3/issue/{args['issue_key']}/transitions",
            body={"transition": {"id": args["transition_id"]}},
        )

    if name == "jira_get_transitions":
        return await jira_request("GET", f"/rest/api/3/issue/{args['issue_key']}/transitions")

    if name == "jira_assign_issue":
        return await jira_request(
            "PUT",
            f"/rest/api/3/issue/{args['issue_key']}/assignee",
            body={"accountId": args.get("account_id")},
        )

    # ── JQL Search ────────────────────────────────────────────────────────────
    if name == "jira_search_issues":
        body: dict = {
            "jql":        args["jql"],
            "maxResults": args.get("max_results", 50),
            "startAt":    args.get("start_at", 0),
        }
        if args.get("fields"):
            body["fields"] = args["fields"].split(",")
        return await jira_request("POST", "/rest/api/3/search", body=body)

    # ── Comments ──────────────────────────────────────────────────────────────
    if name == "jira_get_comments":
        return await jira_request(
            "GET",
            f"/rest/api/3/issue/{args['issue_key']}/comment",
            params={"maxResults": args.get("max_results", 100), "startAt": args.get("start_at", 0)},
        )

    if name == "jira_add_comment":
        return await jira_request(
            "POST",
            f"/rest/api/3/issue/{args['issue_key']}/comment",
            body={"body": _adf_text(args["body"])},
        )

    if name == "jira_update_comment":
        return await jira_request(
            "PUT",
            f"/rest/api/3/issue/{args['issue_key']}/comment/{args['comment_id']}",
            body={"body": _adf_text(args["body"])},
        )

    if name == "jira_delete_comment":
        return await jira_request(
            "DELETE",
            f"/rest/api/3/issue/{args['issue_key']}/comment/{args['comment_id']}",
        )

    # ── Attachments ───────────────────────────────────────────────────────────
    if name == "jira_get_attachments":
        issue = await jira_request("GET", f"/rest/api/3/issue/{args['issue_key']}", params={"fields": "attachment"})
        return issue.get("fields", {}).get("attachment", [])

    if name == "jira_delete_attachment":
        return await jira_request("DELETE", f"/rest/api/3/attachment/{args['attachment_id']}")

    # ── Worklogs ──────────────────────────────────────────────────────────────
    if name == "jira_get_worklogs":
        return await jira_request("GET", f"/rest/api/3/issue/{args['issue_key']}/worklog")

    if name == "jira_add_worklog":
        body: dict = {"timeSpent": args["time_spent"]}
        if args.get("comment"):  body["comment"]  = _adf_text(args["comment"])
        if args.get("started"):  body["started"]  = args["started"]
        return await jira_request("POST", f"/rest/api/3/issue/{args['issue_key']}/worklog", body=body)

    # ── Sprints (Agile API) ───────────────────────────────────────────────────
    if name == "jira_get_board_sprints":
        params: dict = {}
        if args.get("state"): params["state"] = args["state"]
        return await jira_request("GET", f"/rest/agile/1.0/board/{args['board_id']}/sprint", params=params or None)

    if name == "jira_get_sprint_issues":
        return await jira_request(
            "GET",
            f"/rest/agile/1.0/sprint/{args['sprint_id']}/issue",
            params={"maxResults": args.get("max_results", 100)},
        )

    if name == "jira_create_sprint":
        body: dict = {"name": args["name"], "originBoardId": args["board_id"]}
        if args.get("start_date"): body["startDate"] = args["start_date"]
        if args.get("end_date"):   body["endDate"]   = args["end_date"]
        if args.get("goal"):       body["goal"]      = args["goal"]
        return await jira_request("POST", "/rest/agile/1.0/sprint", body=body)

    if name == "jira_update_sprint":
        body: dict = {}
        for key, field in [("name","name"),("state","state"),("start_date","startDate"),
                           ("end_date","endDate"),("goal","goal")]:
            if args.get(key): body[field] = args[key]
        return await jira_request("PUT", f"/rest/agile/1.0/sprint/{args['sprint_id']}", body=body)

    if name == "jira_move_issues_to_sprint":
        return await jira_request(
            "POST",
            f"/rest/agile/1.0/sprint/{args['sprint_id']}/issue",
            body={"issues": args["issue_keys"]},
        )

    # ── Board ─────────────────────────────────────────────────────────────────
    if name == "jira_get_board":
        return await jira_request("GET", f"/rest/agile/1.0/board/{args['board_id']}")

    if name == "jira_get_board_backlog":
        params: dict = {"maxResults": args.get("max_results", 100)}
        if args.get("jql"): params["jql"] = args["jql"]
        return await jira_request("GET", f"/rest/agile/1.0/board/{args['board_id']}/backlog", params=params)

    # ── Projects ──────────────────────────────────────────────────────────────
    if name == "jira_get_project":
        return await jira_request("GET", f"/rest/api/3/project/{args['project_key']}")

    if name == "jira_list_projects":
        return await jira_request("GET", "/rest/api/3/project/search", params={"maxResults": args.get("max_results", 50)})

    if name == "jira_get_project_components":
        return await jira_request("GET", f"/rest/api/3/project/{args['project_key']}/components")

    if name == "jira_get_project_versions":
        return await jira_request("GET", f"/rest/api/3/project/{args['project_key']}/versions")

    # ── Users ─────────────────────────────────────────────────────────────────
    if name == "jira_get_current_user":
        return await jira_request("GET", "/rest/api/3/myself")

    if name == "jira_search_users":
        return await jira_request(
            "GET",
            "/rest/api/3/user/search",
            params={"query": args["query"], "maxResults": args.get("max_results", 20)},
        )

    if name == "jira_get_assignable_users":
        params: dict = {}
        if args.get("project_key"): params["projectKey"] = args["project_key"]
        if args.get("issue_key"):   params["issueKey"]   = args["issue_key"]
        return await jira_request("GET", "/rest/api/3/user/assignable/search", params=params)

    # ── Labels / Fields ───────────────────────────────────────────────────────
    if name == "jira_get_fields":
        return await jira_request("GET", "/rest/api/3/field")

    if name == "jira_get_issue_types":
        project = await jira_request("GET", f"/rest/api/3/project/{args['project_key']}")
        return project.get("issueTypes", [])

    # ── Issue Links ───────────────────────────────────────────────────────────
    if name == "jira_link_issues":
        body: dict = {
            "type":         {"name": args["link_type"]},
            "inwardIssue":  {"key": args["inward_issue_key"]},
            "outwardIssue": {"key": args["outward_issue_key"]},
        }
        if args.get("comment"):
            body["comment"] = {"body": _adf_text(args["comment"])}
        return await jira_request("POST", "/rest/api/3/issueLink", body=body)

    if name == "jira_get_link_types":
        return await jira_request("GET", "/rest/api/3/issueLinkType")

    # ── Epics ─────────────────────────────────────────────────────────────────
    if name == "jira_get_board_epics":
        params: dict = {"maxResults": args.get("max_results", 50)}
        if args.get("done") is not None: params["done"] = str(args["done"]).lower()
        return await jira_request("GET", f"/rest/agile/1.0/board/{args['board_id']}/epic", params=params)

    if name == "jira_get_epic_issues":
        return await jira_request(
            "GET",
            f"/rest/agile/1.0/epic/{args['epic_key']}/issue",
            params={"maxResults": args.get("max_results", 100)},
        )

    return {"error": f"Unknown tool: {name}"}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _adf_text(text: str) -> dict:
    """Wrap plain text in Atlassian Document Format (ADF)."""
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": text}],
            }
        ],
    }


# ── Entry point ───────────────────────────────────────────────────────────────

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
