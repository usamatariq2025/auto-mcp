import asyncio
from fastapi import FastAPI, HTTPException
import httpx
from typing import List, Dict, Any

app = FastAPI()

BASE_URL = "https://jsonplaceholder.typicode.com"


async def fetch_data(endpoint: str) -> Any:
    """Fetch data from the given endpoint using HTTP GET method.

    Args:
        endpoint (str): The endpoint to fetch data from.

    Raises:
        HTTPException: If the request fails.

    Returns:
        Any: The JSON response from the API.
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{BASE_URL}{endpoint}")
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/posts", response_model=List[Dict[str, Any]])
async def get_posts() -> List[Dict[str, Any]]:
    """Retrieve all posts.

    Returns:
        List[Dict[str, Any]]: A list of posts.
    """
    return await fetch_data("/posts")


@app.get("/posts/1", response_model=Dict[str, Any])
async def get_post_1() -> Dict[str, Any]:
    """Retrieve the post with ID 1.

    Returns:
        Dict[str, Any]: The post with ID 1.
    """
    return await fetch_data("/posts/1")


@app.get("/posts/1/comments", response_model=List[Dict[str, Any]])
async def get_post_1_comments() -> List[Dict[str, Any]]:
    """Retrieve comments for the post with ID 1.

    Returns:
        List[Dict[str, Any]]: A list of comments for post ID 1.
    """
    return await fetch_data("/posts/1/comments")


@app.get("/comments", response_model=List[Dict[str, Any]])
async def get_comments() -> List[Dict[str, Any]]:
    """Retrieve all comments.

    Returns:
        List[Dict[str, Any]]: A list of all comments.
    """
    return await fetch_data("/comments")


@app.post("/posts", response_model=Dict[str, Any])
async def post_posts(post: Dict[str, Any]) -> Dict[str, Any]:
    """Create a new post.

    Args:
        post (Dict[str, Any]): The post data to create.

    Returns:
        Dict[str, Any]: The created post data.
    
    Raises:
        HTTPException: If the request fails.
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(f"{BASE_URL}/posts", json=post)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))


@app.put("/posts/1", response_model=Dict[str, Any])
async def put_posts_1(post: Dict[str, Any]) -> Dict[str, Any]:
    """Update the post with ID 1.

    Args:
        post (Dict[str, Any]): The updated post data.

    Returns:
        Dict[str, Any]: The updated post data.
    
    Raises:
        HTTPException: If the request fails.
    
   """
   try:
       async with httpx.AsyncClient() as client:
           response = await client.put(f"{BASE_URL}/posts/1", json=post)
           response.raise_for_status()
           return response.json()
   except httpx.HTTPStatusError as e:
       raise HTTPException(status_code=e.response.status_code,
                           detail=str(e))


@app.patch("/posts/1", response_model=Dict[str, Any])
async def patch_posts_1(post: Dict[str, Any]) -> Dict[str, Any]:
   """Partially update the post with ID 1.

   Args:
       post (Dict[str, Any]): The partial data to update the post with.

   Returns:
       Dict[str, Any]: The updated post data.
    
   Raises:
       HTTPException: If the request fails.
   
   """
   try:
       async with httpx.AsyncClient() as client:
           response = await client.patch(f"{BASE_URL}/posts/1", json=post)
           response.raise_for_status()
           return response.json()
   except httpx.HTTPStatusError as e:
       raise HTTPException(status_code=e.response.status_code,
                           detail=str(e))


@app.delete("/posts/1")
async def delete_posts_1() -> None:
   """Delete the post with ID 1.

   Raises:
       HTTPException: If the request fails.
   """
   try:
       async with httpx.AsyncClient() as client:
           response = await client.delete(f"{BASE_URL}/posts/1")
           response.raise_for_status()
   except httpx.HTTPStatusError as e:
       raise HTTPException(status_code=e.response.status_code,
                           detail=str(e))


# Additional endpoints can be defined in a similar way following this pattern.


if __name__ == "__main__":
   import uvicorn

   uvicorn.run(app)