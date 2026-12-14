# Model Context Protocol (MCP) Server Documentation

## Overview
`mcp-server/server.py` implements a standalone MCP Server using the official Python `mcp` SDK (`mcp.server.mcpserver.MCPServer`, v2.x).

## Exposed Tools (6)
1. `get_student_skills(student_email, api_token?)` — Reads verified and profile skills from MongoDB (`MCP_API_TOKEN` validated when configured).
2. `analyze_skill_gap(career_title, current_skills)` — Computes deterministic skill gap breakdown against role benchmarks.
3. `get_career_requirements(career_title_or_slug)` — Fetches required skills, courses, and career paths.
4. `recommend_careers(current_skills, interests, branch)` — Computes weighted career compatibility rankings.
5. `generate_learning_roadmap(career_title, missing_skills, weak_skills, weekly_hours, target_weeks)` — Produces a 3-tier Beginner/Intermediate/Advanced learning plan.
6. `search_learning_resources(category?, level?, query?)` — Searches curated learning resources.

## Running & Testing the MCP Server
```bash
# Run automated stdio client verification (discovers and executes all 6 tools)
.\backend\.venv\Scripts\python.exe .\mcp-server\test_client.py

# Run MCP Server directly over stdio for an MCP client (e.g., Claude Desktop / Antigravity)
.\backend\.venv\Scripts\python.exe .\mcp-server\server.py
```
