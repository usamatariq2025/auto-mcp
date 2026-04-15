"""Tests for the deterministic MCP server generator (no LLM needed)."""
import ast
import pytest
from shared.mcp_deterministic_generator import generate_mcp_server_code


SAMPLE_TOOLS = [
    {
        "name": "get_users",
        "description": "Fetch all users",
        "method": "GET",
        "path": "/users",
        "parameters": [],
    },
    {
        "name": "get_user_by_id",
        "description": "Fetch a single user by ID",
        "method": "GET",
        "path": "/users/{id}",
        "parameters": [
            {"name": "id", "type": "integer", "required": True, "description": "User ID"}
        ],
    },
    {
        "name": "create_user",
        "description": "Create a new user",
        "method": "POST",
        "path": "/users",
        "parameters": [
            {"name": "name", "type": "string", "required": True, "description": "User name"},
            {"name": "email", "type": "string", "required": True, "description": "Email"},
        ],
    },
]


class TestBasicGeneration:
    def test_generates_code(self):
        code = generate_mcp_server_code(SAMPLE_TOOLS)
        assert isinstance(code, str)
        assert len(code) > 100

    def test_generated_code_is_valid_python(self):
        code = generate_mcp_server_code(SAMPLE_TOOLS)
        # Should parse without syntax errors
        ast.parse(code)

    def test_contains_fastmcp_import(self):
        code = generate_mcp_server_code(SAMPLE_TOOLS)
        assert "fastmcp" in code.lower() or "FastMCP" in code

    def test_contains_server_instance(self):
        code = generate_mcp_server_code(SAMPLE_TOOLS)
        assert "FastMCP(" in code

    def test_contains_tool_decorators(self):
        code = generate_mcp_server_code(SAMPLE_TOOLS)
        assert "@" in code
        assert ".tool" in code

    def test_contains_main_guard(self):
        code = generate_mcp_server_code(SAMPLE_TOOLS)
        assert '__name__' in code and '__main__' in code


class TestToolFunctions:
    def test_all_tools_present(self):
        code = generate_mcp_server_code(SAMPLE_TOOLS)
        for tool in SAMPLE_TOOLS:
            assert tool["name"] in code

    def test_single_tool(self):
        tools = [{"name": "hello", "description": "Say hello", "parameters": []}]
        code = generate_mcp_server_code(tools)
        assert "hello" in code
        ast.parse(code)


class TestCustomParameters:
    def test_custom_server_name(self):
        code = generate_mcp_server_code(
            SAMPLE_TOOLS,
            server_name="my_custom_server",
        )
        assert "my_custom_server" in code

    def test_default_spec_filename_accepted(self):
        """Should not crash when default_spec_filename is passed."""
        code = generate_mcp_server_code(
            SAMPLE_TOOLS,
            server_name="Generated MCP Server (Deterministic Fallback)",
            default_spec_filename="temp_api_spec.json",
        )
        assert isinstance(code, str)
        ast.parse(code)

    def test_empty_server_name_uses_default(self):
        code = generate_mcp_server_code(SAMPLE_TOOLS, server_name="")
        assert isinstance(code, str)
        ast.parse(code)


class TestEdgeCases:
    def test_empty_tools_raises(self):
        with pytest.raises(ValueError):
            generate_mcp_server_code([])

    def test_tool_with_no_parameters(self):
        tools = [
            {"name": "ping", "description": "Ping the server", "parameters": []}
        ]
        code = generate_mcp_server_code(tools)
        ast.parse(code)

    def test_tool_with_many_parameters(self):
        params = [
            {"name": f"param_{i}", "type": "string", "description": f"Param {i}"}
            for i in range(10)
        ]
        tools = [{"name": "complex_tool", "description": "Many params", "parameters": params}]
        code = generate_mcp_server_code(tools)
        ast.parse(code)

    def test_tool_with_special_chars_in_description(self):
        tools = [
            {
                "name": "search",
                "description": 'Search for items with "quotes" & <special> chars',
                "parameters": [],
            }
        ]
        code = generate_mcp_server_code(tools)
        ast.parse(code)
