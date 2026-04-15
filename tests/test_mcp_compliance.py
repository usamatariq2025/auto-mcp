"""Tests for the MCP compliance checker."""
import pytest
from agents.validator.mcp_compliance import check_mcp_compliance, MCPInspector


GOOD_MCP_CODE = '''from fastmcp import FastMCP
import httpx

mcp = FastMCP("test_server")

@mcp.tool
async def get_user(user_id: str) -> str:
    """Get user by ID."""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"https://api.example.com/users/{user_id}")
            return resp.text
    except Exception as e:
        return f"Error: {e}"

if __name__ == "__main__":
    mcp.run()
'''

MINIMAL_MCP_CODE = '''from fastmcp import FastMCP

mcp = FastMCP("minimal")

@mcp.tool
def hello(name: str) -> str:
    """Say hello."""
    return f"Hello {name}"

if __name__ == "__main__":
    mcp.run()
'''


class TestGoodCode:
    def test_good_code_no_critical_issues(self):
        issues = check_mcp_compliance(GOOD_MCP_CODE)
        critical = [i for i in issues if i.severity == "critical"]
        assert len(critical) == 0

    def test_minimal_code_passes(self):
        issues = check_mcp_compliance(MINIMAL_MCP_CODE)
        critical = [i for i in issues if i.severity == "critical"]
        assert len(critical) == 0


class TestMissingImport:
    def test_no_fastmcp_import(self):
        code = '''mcp = FastMCP("test")

@mcp.tool
def hello() -> str:
    """Say hello."""
    return "hello"
'''
        issues = check_mcp_compliance(code)
        codes = [i.code for i in issues]
        assert "MCP_NO_IMPORT" in codes

    def test_alternative_import_accepted(self):
        code = '''from mcp import FastMCP
mcp = FastMCP("test")

@mcp.tool
def hello() -> str:
    """Say hello."""
    return "hello"

if __name__ == "__main__":
    mcp.run()
'''
        issues = check_mcp_compliance(code)
        codes = [i.code for i in issues]
        assert "MCP_NO_IMPORT" not in codes


class TestMissingInstance:
    def test_no_instance(self):
        code = '''from fastmcp import FastMCP

@mcp.tool
def hello() -> str:
    """Say hello."""
    return "hello"
'''
        issues = check_mcp_compliance(code)
        codes = [i.code for i in issues]
        assert "MCP_NO_INSTANCE" in codes


class TestMissingTools:
    def test_no_tool_decorator(self):
        code = '''from fastmcp import FastMCP

mcp = FastMCP("test")

def hello() -> str:
    """Say hello."""
    return "hello"

if __name__ == "__main__":
    mcp.run()
'''
        issues = check_mcp_compliance(code)
        codes = [i.code for i in issues]
        assert "MCP_NO_TOOLS" in codes


class TestMissingDocstring:
    def test_tool_without_docstring(self):
        code = '''from fastmcp import FastMCP
mcp = FastMCP("test")

@mcp.tool
def hello(name: str) -> str:
    return f"Hello {name}"

if __name__ == "__main__":
    mcp.run()
'''
        issues = check_mcp_compliance(code)
        codes = [i.code for i in issues]
        assert "MCP_TOOL_NO_DOCSTRING" in codes


class TestMissingTypeHints:
    def test_tool_without_return_type(self):
        code = '''from fastmcp import FastMCP
mcp = FastMCP("test")

@mcp.tool
def hello(name: str):
    """Say hello."""
    return f"Hello {name}"

if __name__ == "__main__":
    mcp.run()
'''
        issues = check_mcp_compliance(code)
        codes = [i.code for i in issues]
        assert "MCP_TOOL_NO_RETURN_TYPE" in codes

    def test_tool_without_param_type(self):
        code = '''from fastmcp import FastMCP
mcp = FastMCP("test")

@mcp.tool
def hello(name) -> str:
    """Say hello."""
    return f"Hello {name}"

if __name__ == "__main__":
    mcp.run()
'''
        issues = check_mcp_compliance(code)
        codes = [i.code for i in issues]
        assert "MCP_TOOL_NO_PARAM_TYPE" in codes


class TestServerRun:
    def test_no_run_call(self):
        code = '''from fastmcp import FastMCP
mcp = FastMCP("test")

@mcp.tool
def hello(name: str) -> str:
    """Say hello."""
    return f"Hello {name}"
'''
        issues = check_mcp_compliance(code)
        codes = [i.code for i in issues]
        assert "MCP_NO_RUN" in codes


class TestHttpTimeouts:
    def test_http_without_timeout(self):
        code = '''from fastmcp import FastMCP
import httpx

mcp = FastMCP("test")

@mcp.tool
async def fetch(url: str) -> str:
    """Fetch URL."""
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(url)
            return resp.text
    except Exception as e:
        return str(e)

if __name__ == "__main__":
    mcp.run()
'''
        issues = check_mcp_compliance(code)
        codes = [i.code for i in issues]
        assert "MCP_NO_HTTP_TIMEOUT" in codes


class TestSyntaxErrorHandling:
    def test_syntax_error_returns_empty(self):
        """MCP compliance should return empty list for syntax errors (handled elsewhere)."""
        issues = check_mcp_compliance("def foo(\n    pass")
        assert issues == []


class TestSeverityLevels:
    def test_critical_issues_are_critical(self):
        code = "x = 1"  # No MCP stuff at all
        issues = check_mcp_compliance(code)
        for issue in issues:
            if issue.code in ("MCP_NO_IMPORT", "MCP_NO_INSTANCE", "MCP_NO_TOOLS"):
                assert issue.severity == "critical"

    def test_suggestions_have_zero_deduction(self):
        code = '''from fastmcp import FastMCP
mcp = FastMCP("test")

@mcp.tool
def Hello(name: str) -> str:
    """Say hello."""
    return f"Hello {name}"

if __name__ == "__main__":
    mcp.run()
'''
        issues = check_mcp_compliance(code)
        for issue in issues:
            if issue.severity == "suggestion":
                assert issue.points_deducted == 0
