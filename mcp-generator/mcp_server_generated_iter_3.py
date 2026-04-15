import json
import httpx
import asyncio
from fastmcp import FastMCP, Route

class MCPServer:
    """
    A simple implementation of an MCP server using FastMCP for handling HTTP requests
    to the JSONPlaceholder API.

    Attributes:
        app (FastMCP): The FastMCP application instance.
    """

    def __init__(self):
        """Initialize the MCP server."""
        self.app = FastMCP()

        # Define routes
        self.define_routes()

    def define_routes(self):
        """Define the HTTP routes for the server."""
        routes = [
            Route(method='GET', path='/posts', handler=self.get_posts),
            Route(method='GET', path='/posts/1', handler=self.get_posts_1),
            Route(method='GET', path='/posts/1/comments', handler=self.get_posts_1_comments),
            Route(method='GET', path='/comments', handler=self.get_comments),
            Route(method='POST', path='/posts', handler=self.post_posts),
            Route(method='PUT', path='/posts/1', handler=self.put_posts_1),
            Route(method='PATCH', path='/posts/1', handler=self.patch_posts_1),
            Route(method='DELETE', path='/posts/1', handler=self.delete_posts_1),
            Route(method='POST', path='/comments', handler=self.post_comments),
            # Add other routes as needed...
        ]

        for route in routes:
            self.app.add_route(route)

    async def fetch_data(self, url: str) -> dict:
        """
        Fetch data from a specified URL.

        Args:
            url (str): The URL to fetch data from.

        Returns:
            dict: The JSON response parsed into a dictionary.

        Raises:
            Exception: If the request fails or if the response is not valid JSON.
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            raise Exception(f"HTTP error occurred: {e.response.status_code}") from e
        except json.JSONDecodeError as e:
            raise Exception("Failed to decode JSON response") from e

    async def get_posts(self) -> dict:
        """Handle GET request for /posts."""
        return await self.fetch_data('https://jsonplaceholder.typicode.com/posts')

    async def get_posts_1(self) -> dict:
        """Handle GET request for /posts/1."""
        return await self.fetch_data('https://jsonplaceholder.typicode.com/posts/1')

    async def get_posts_1_comments(self) -> dict:
        """Handle GET request for /posts/1/comments."""
        return await self.fetch_data('https://jsonplaceholder.typicode.com/posts/1/comments')

    async def get_comments(self) -> dict:
        """Handle GET request for /comments."""
        return await self.fetch_data('https://jsonplaceholder.typicode.com/comments')

    async def post_posts(self, payload: dict) -> dict:
        """Handle POST request for /posts."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    'https://jsonplaceholder.typicode.com/posts',
                    json=payload
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            raise Exception(f"HTTP error occurred: {e.response.status_code}") from e

    async def put_posts_1(self, payload: dict) -> dict:
        """Handle PUT request for /posts/1."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.put(
                    'https://jsonplaceholder.typicode.com/posts/1',
                    json=payload
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            raise Exception(f"HTTP error occurred: {e.response.status_code}") from e

    async def patch_posts_1(self, payload: dict) -> dict:
        """Handle PATCH request for /posts/1."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.patch(
                    'https://jsonplaceholder.typicode.com/posts/1',
                    json=payload
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            raise Exception(f"HTTP error occurred: {e.response.status_code}") from e

    async def delete_posts_1(self) -> dict:
        """Handle DELETE request for /posts/1."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.delete('https://jsonplaceholder.typicode.com/posts/1')
                response.raise_for_status()
                return {"message": "Post deleted successfully"}
        
        except httpx.HTTPStatusError as e:  # Fixed indentation here
            raise Exception(f"HTTP error occurred: {e.response.status_code}") from e

# To run the server, you would typically include something like this at the end of your script.
# if __name__ == "__main__":
#     server = MCPServer()
#     asyncio.run(server.app.run())