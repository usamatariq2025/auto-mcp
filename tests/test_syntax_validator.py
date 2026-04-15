"""Tests for the syntax validator."""
import pytest
from agents.validator.syntax_validator import validate_syntax


class TestValidSyntax:
    def test_simple_valid_code(self):
        is_valid, issue = validate_syntax("x = 1\nprint(x)")
        assert is_valid is True
        assert issue is None

    def test_function_definition(self):
        code = "def foo(x: int) -> int:\n    return x + 1"
        is_valid, issue = validate_syntax(code)
        assert is_valid is True

    def test_class_definition(self):
        code = "class Foo:\n    def bar(self):\n        pass"
        is_valid, issue = validate_syntax(code)
        assert is_valid is True

    def test_async_function(self):
        code = "import asyncio\nasync def foo():\n    await asyncio.sleep(1)"
        is_valid, issue = validate_syntax(code)
        assert is_valid is True

    def test_empty_code(self):
        is_valid, issue = validate_syntax("")
        assert is_valid is True

    def test_comments_only(self):
        is_valid, issue = validate_syntax("# just a comment\n# another")
        assert is_valid is True

    def test_multiline_string(self):
        code = '"""\nMultiline\ndocstring\n"""\nx = 1'
        is_valid, issue = validate_syntax(code)
        assert is_valid is True

    def test_fastmcp_server_code(self):
        code = '''from fastmcp import FastMCP

mcp = FastMCP("test_server")

@mcp.tool
async def get_data(query: str) -> str:
    """Get data."""
    return f"result for {query}"

if __name__ == "__main__":
    mcp.run()
'''
        is_valid, issue = validate_syntax(code)
        assert is_valid is True


class TestInvalidSyntax:
    def test_missing_colon(self):
        is_valid, issue = validate_syntax("def foo()\n    pass")
        assert is_valid is False
        assert issue is not None
        assert issue.code == "SYNTAX_ERROR"
        assert issue.severity == "critical"
        assert issue.category == "syntax"

    def test_unmatched_parenthesis(self):
        is_valid, issue = validate_syntax("print((1 + 2)")
        assert is_valid is False
        assert issue is not None

    def test_invalid_keyword(self):
        is_valid, issue = validate_syntax("deff foo():\n    pass")
        assert is_valid is False

    def test_indentation_error(self):
        is_valid, issue = validate_syntax("if True:\npass")
        assert is_valid is False

    def test_error_has_line_number(self):
        code = "x = 1\ny = 2\ndef foo(\n    pass"
        is_valid, issue = validate_syntax(code)
        assert is_valid is False
        assert issue.line is not None
        assert issue.line > 0

    def test_error_has_suggestion(self):
        is_valid, issue = validate_syntax("def foo()\n    pass")
        assert is_valid is False
        assert issue.suggestion is not None
        assert len(issue.suggestion) > 0

    def test_error_points_deducted(self):
        is_valid, issue = validate_syntax("def foo()\n    pass")
        assert is_valid is False
        assert issue.points_deducted is not None
        assert issue.points_deducted <= 40  # Capped at 40
