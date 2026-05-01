"""MCP tool bridge (stub — extend with mcp-python client or stdio transport)."""

from app.config import get_settings


def run_mcp_tools_hint(user_message: str) -> str:
    """Placeholder until MCP client is wired."""
    settings = get_settings()
    if not settings.mcp_enabled:
        return (
            "MCP is disabled (set MCP_ENABLED=true in .env to experiment). "
            "Wire mcp_agent to your MCP server and tool schemas here."
        )
    return (
        f"[MCP stub] Would route: {user_message[:200]!r} … "
        "Implement ClientSession + stdio_server or HTTP bridge."
    )
