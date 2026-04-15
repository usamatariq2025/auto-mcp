@echo off
title MCPValidator - Fix and Re-Push to GitHub
color 0E

echo ============================================
echo   Fixing .venv/.claude issue and Re-Push
echo ============================================
echo.

:: Step 1: Delete remote branch
echo [1/7] Deleting remote branch 'MCPValidatorFinal'...
git push origin --delete MCPValidatorFinal 2>nul
echo.

:: Step 2: Delete local branch and go to main/master
echo [2/7] Cleaning up local branches...
git checkout --orphan temp_branch
git checkout -b main 2>nul
git branch -D MCPValidatorFinal 2>nul
git branch -D temp_branch 2>nul
echo.

:: Step 3: Remove .venv and .claude from git cache
echo [3/7] Removing .venv and .claude from git tracking...
git rm -rf --cached .venv 2>nul
git rm -rf --cached .claude 2>nul
echo.

:: Step 4: Create fresh branch
echo [4/7] Creating fresh branch 'MCPValidatorFinal'...
git checkout -b MCPValidatorFinal
echo.

:: Step 5: Stage all files (now .gitignore will exclude .venv and .claude)
echo [5/7] Staging files (with .gitignore active)...
git add .
echo.

:: Step 6: Commit
echo [6/7] Creating commit...
git commit -m "MCPValidator: AI-Powered MCP Server Generator with Intelligent Validation

Features:
- Multi-agent architecture (5 specialized agents)
- 4-layer validation system (Syntax, Static, MCP Compliance, Regression)
- Iterative improvement with fix instructions
- Real-time WebSocket telemetry
- Multiple input format support (OpenAPI, Postman, URL, SDK, tools.json)
- FastMCP server code generation
- OpenAI and Google AI integration"
echo.

:: Step 7: Force push to GitHub
echo [7/7] Pushing to GitHub (branch: MCPValidatorFinal)...
git push -u origin MCPValidatorFinal --force
echo.

echo ============================================
echo   Done! Clean push complete.
echo ============================================
echo.
echo Branch: MCPValidatorFinal
echo Repository: https://github.com/arshadujala/IAE-AutoMCP
echo.
echo .venv and .claude are now EXCLUDED!
echo.
pause
