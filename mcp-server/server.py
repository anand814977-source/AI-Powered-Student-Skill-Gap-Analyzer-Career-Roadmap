"""Model Context Protocol (MCP) Server for SkillGap AI Platform using official mcp 2.x SDK."""

from typing import Any, Dict, List, Optional

from mcp.server.mcpserver import MCPServer

from tools.career_tools import (
    AnalyzeSkillGapInput,
    CareerRequirementsInput,
    GenerateRoadmapInput,
    RecommendCareersInput,
    SearchResourcesInput,
    StudentSkillsInput,
    tool_analyze_skill_gap,
    tool_generate_learning_roadmap,
    tool_get_career_requirements,
    tool_get_student_skills,
    tool_recommend_careers,
    tool_search_learning_resources,
)

mcp = MCPServer("SkillGap AI Career Guidance MCP Server")


@mcp.tool()
async def get_student_skills(student_email: str, api_token: Optional[str] = None) -> Dict[str, Any]:
    """Retrieve a student's verified and self-reported skill profile from MongoDB."""
    validated = StudentSkillsInput(student_email=student_email, api_token=api_token)
    return await tool_get_student_skills(validated)


@mcp.tool()
async def analyze_skill_gap(
    career_title: str, current_skills: Optional[Dict[str, float]] = None
) -> Dict[str, Any]:
    """Calculate deterministic skill gaps between current student skills and target career benchmarks."""
    validated = AnalyzeSkillGapInput(
        career_title=career_title, current_skills=current_skills or {}
    )
    return await tool_analyze_skill_gap(validated)


@mcp.tool()
async def get_career_requirements(career_title_or_slug: str) -> Dict[str, Any]:
    """Fetch required skills, courses, and opportunities for a target career role."""
    validated = CareerRequirementsInput(career_title_or_slug=career_title_or_slug)
    return await tool_get_career_requirements(validated)


@mcp.tool()
async def recommend_careers(
    current_skills: Optional[Dict[str, float]] = None,
    interests: Optional[List[str]] = None,
    branch: str = "Computer Science",
) -> Dict[str, Any]:
    """Rank all supported tech careers by compatibility percentage."""
    validated = RecommendCareersInput(
        current_skills=current_skills or {},
        interests=interests or [],
        branch=branch,
    )
    return await tool_recommend_careers(validated)


@mcp.tool()
async def generate_learning_roadmap(
    career_title: str,
    missing_skills: Optional[List[str]] = None,
    weak_skills: Optional[List[str]] = None,
    weekly_hours: int = 12,
    target_weeks: int = 12,
) -> Dict[str, Any]:
    """Generate a Beginner, Intermediate, and Advanced learning roadmap targeting verified skill gaps."""
    validated = GenerateRoadmapInput(
        career_title=career_title,
        missing_skills=missing_skills or [],
        weak_skills=weak_skills or [],
        weekly_hours=weekly_hours,
        target_weeks=target_weeks,
    )
    return await tool_generate_learning_roadmap(validated)


@mcp.tool()
async def search_learning_resources(
    category: Optional[str] = None,
    level: Optional[str] = None,
    query: Optional[str] = None,
) -> Dict[str, Any]:
    """Search curated learning resources by skill category, difficulty level, or keyword."""
    validated = SearchResourcesInput(category=category, level=level, query=query)
    return await tool_search_learning_resources(validated)


if __name__ == "__main__":
    mcp.run()
