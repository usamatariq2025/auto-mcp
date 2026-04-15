import httpx
import asyncio
from fastapi import FastAPI, HTTPException
from typing import List, Dict, Any
from fastmcp import FastMCP  # Importing FastMCP

app = FastAPI()
mcp = FastMCP("jsonplaceholder_server")  # Creating a FastMCP server instance

BASE_URL = "https://jsonplaceholder.typicode.com"

@app.get("/posts", response_model=List[Dict[str, Any]])
async def get_posts() -> List[Dict[str, Any]]:
    """
    Retrieve a list of all posts from the JSONPlaceholder API.

    Returns:
        List[Dict[str, Any]]: A list of posts in JSON format.
    
    Raises:
        HTTPException: If there is an error retrieving the posts.
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:  # Added timeout
            response = await client.get(f"{BASE_URL}/posts")
            response.raise_for_status()  # Raise an error for bad responses
            return response.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/posts/1", response_model=Dict[str, Any])
async def get_post_1() -> Dict[str, Any]:
    """
    Retrieve the post with ID 1 from the JSONPlaceholder API.

    Returns:
        Dict[str, Any]: The post with ID 1 in JSON format.
    
    Raises:
        HTTPException: If there is an error retrieving the post.
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:  # Added timeout
            response = await client.get(f"{BASE_URL}/posts/1")
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/posts/1/comments", response_model=List[Dict[str, Any]])
async def get_post_1_comments() -> List[Dict[str, Any]]:
    """
    Retrieve comments for the post with ID 1 from the JSONPlaceholder API.

    Returns:
        List[Dict[str, Any]]: A list of comments for the post with ID 1 in JSON format.
    
    Raises:
        HTTPException: If there is an error retrieving the comments.
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:  # Added timeout
            response = await client.get(f"{BASE_URL}/posts/1/comments")
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/comments", response_model=List[Dict[str, Any]])
async def get_comments() -> List[Dict[str, Any]]:
    """
    Retrieve a list of all comments from the JSONPlaceholder API.

    Returns:
        List[Dict[str, Any]]: A list of comments in JSON format.
    
    Raises:
        HTTPException: If there is an error retrieving the comments.
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:  # Added timeout
            response = await client.get(f"{BASE_URL}/comments")
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Registering tools to expose functionality to clients
@mcp.tool(name="get_posts_tool", description="Retrieve all posts.")
async def get_posts_tool() -> List[Dict[str, Any]]:
   return await get_posts()

@mcp.tool(name="get_post_1_tool", description="Retrieve post with ID 1.")
async def get_post_1_tool() -> Dict[str, Any]:
   return await get_post_1()

@mcp.tool(name="get_post_1_comments_tool", description="Retrieve comments for post with ID 1.")
async def get_post_1_comments_tool() -> List[Dict[str, Any]]:
   return await get_post_1_comments()

@mcp.tool(name="get_comments_tool", description="Retrieve all comments.")
async def get_comments_tool() -> List[Dict[str, Any]]:
   return await get_comments()

# To run the application use a command like `uvicorn filename:app --reload`
if __name__ == "__main__":
   mcp.run()  # Starting the MCP server