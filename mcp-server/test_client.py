"""Automated MCP client test demonstrating real stdio MCP tool discovery and execution."""

import asyncio
import json
import sys
from pathlib import Path

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


async def main() -> None:
    mcp_dir = Path(__file__).resolve().parent
    server_script = mcp_dir / "server.py"
    python_exe = sys.executable

    server_params = StdioServerParameters(
        command=python_exe,
        args=[str(server_script)],
        cwd=str(mcp_dir),
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools_response = await session.list_tools()
            tool_names = [t.name for t in tools_response.tools]
            print("Discovered MCP Tools:", tool_names)
            assert len(tool_names) == 6, f"Expected 6 tools, got {tool_names}"

            req_res = await session.call_tool(
                "get_career_requirements", {"career_title_or_slug": "Data Scientist"}
            )
            print("\n[1] get_career_requirements('Data Scientist'):")
            print(req_res.content[0].text[:400])

            gap_res = await session.call_tool(
                "analyze_skill_gap",
                {
                    "career_title": "Data Scientist",
                    "current_skills": {"Python": 75, "SQL": 40, "Machine Learning": 25},
                },
            )
            print("\n[2] analyze_skill_gap:")
            gap_json = json.loads(gap_res.content[0].text)
            print(
                f"Overall Score={gap_json['overall_skill_score']}%, "
                f"Gap={gap_json['overall_gap_percentage']}%, Missing={gap_json['missing_skills']}"
            )

            rec_res = await session.call_tool(
                "recommend_careers",
                {
                    "current_skills": {"Python": 80, "SQL": 65, "Web Development": 75},
                    "interests": ["AI", "Backend"],
                    "branch": "Computer Science",
                },
            )
            print("\n[3] recommend_careers top match:")
            rec_json = json.loads(rec_res.content[0].text)
            print(rec_json["recommendations"][0])

            road_res = await session.call_tool(
                "generate_learning_roadmap",
                {
                    "career_title": "Data Scientist",
                    "missing_skills": ["Statistics", "Artificial Intelligence"],
                    "weak_skills": ["SQL", "Machine Learning"],
                    "weekly_hours": 12,
                    "target_weeks": 12,
                },
            )
            road_json = json.loads(road_res.content[0].text)
            print(f"\n[4] generate_learning_roadmap tasks={len(road_json['roadmap']['tasks'])}")

            res_search = await session.call_tool(
                "search_learning_resources", {"category": "Python"}
            )
            print(f"\n[5] search_learning_resources('Python'): {res_search.content[0].text[:250]}")

            skills_res = await session.call_tool(
                "get_student_skills", {"student_email": "demo@student.edu"}
            )
            print(f"\n[6] get_student_skills: {skills_res.content[0].text}")

    print("\nALL 6 MCP TOOLS EXECUTED SUCCESSFULLY.")


if __name__ == "__main__":
    asyncio.run(main())
