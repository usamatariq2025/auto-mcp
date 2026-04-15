import httpx
import asyncio
from fastapi import FastAPI, HTTPException
from typing import List, Dict, Any

app = FastAPI()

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
        async with httpx.AsyncClient() as client:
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
        async with httpx.AsyncClient() as client:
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
        async with httpx.AsyncClient() as client:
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
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{BASE_URL}/comments")
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Additional endpoints would follow the same pattern...

# To run the application use a command like `uvicorn filename:app --reload`