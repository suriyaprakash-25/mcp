"""
MCP-compatible FastAPI server for uploading videos to YouTube Shorts and Instagram Reels.
"""

import os
import json
import tempfile
import asyncio
import logging
import shutil
from typing import List, Optional, Dict, Any
from pathlib import Path

import uvicorn
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from dotenv import load_dotenv
import aiofiles
import httpx
import requests

# Google/YouTube imports
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

# MCP imports
from fastmcp import FastMCP

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="YouTube Shorts & Instagram Reels MCP Server",
    description="MCP-compatible server for uploading videos to YouTube Shorts and Instagram Reels",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize MCP
mcp = FastMCP("Video Upload Server")

# Configuration
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE_MB", "100")) * 1024 * 1024  # Convert to bytes
ALLOWED_EXTENSIONS = os.getenv("ALLOWED_VIDEO_EXTENSIONS", "mp4,mov,avi,mkv,webm").split(",")

# Pydantic models
class YouTubeUploadResponse(BaseModel):
    success: bool
    video_id: Optional[str] = None
    watch_url: Optional[str] = None
    error: Optional[str] = None

class InstagramUploadResponse(BaseModel):
    success: bool
    reel_id: Optional[str] = None
    permalink: Optional[str] = None
    error: Optional[str] = None

class ErrorResponse(BaseModel):
    success: bool = False
    error: str

# Utility functions
def validate_file(file: UploadFile) -> None:
    """Validate uploaded file."""
    if file.size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB"
        )
    
    file_extension = file.filename.split(".")[-1].lower()
    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed extensions: {', '.join(ALLOWED_EXTENSIONS)}"
        )

async def save_temp_file(file: UploadFile) -> str:
    """Save uploaded file to temporary location."""
    temp_dir = tempfile.mkdtemp()
    temp_path = os.path.join(temp_dir, file.filename)
    
    async with aiofiles.open(temp_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    return temp_path

def get_video_duration(file_path: str) -> float:
    """Get video duration in seconds using ffprobe."""
    try:
        import subprocess
        # Use ffprobe to get accurate duration
        cmd = [
            'ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
            '-of', 'csv=p=0', file_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode == 0 and result.stdout.strip():
            duration = float(result.stdout.strip())
            return duration
        else:
            # Fallback to file size estimation
            file_size = os.path.getsize(file_path)
            estimated_duration = (file_size / (1024 * 1024)) * 8  # Rough estimation
            return min(estimated_duration, 59.0)
    except Exception as e:
        logger.warning(f"Could not get video duration: {e}")
        return 45.0  # Default fallback

# YouTube API functions
def refresh_youtube_token() -> Credentials:
    """Refresh YouTube OAuth token."""
    creds = Credentials(
        token=os.getenv("YOUTUBE_ACCESS_TOKEN"),
        refresh_token=os.getenv("YOUTUBE_REFRESH_TOKEN"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.getenv("YOUTUBE_CLIENT_ID"),
        client_secret=os.getenv("YOUTUBE_CLIENT_SECRET"),
        scopes=['https://www.googleapis.com/auth/youtube.upload']
    )

    # Always try to refresh to ensure we have a valid token
    try:
        creds.refresh(Request())
    except Exception as e:
        print(f"Token refresh failed: {e}")
        # If refresh fails, we'll still try with the existing token

    return creds

async def upload_to_youtube(
    file_path: str,
    title: str,
    description: str,
    tags: List[str]
) -> YouTubeUploadResponse:
    """Upload video to YouTube."""
    try:
        # Get credentials
        creds = refresh_youtube_token()
        youtube = build('youtube', 'v3', credentials=creds)
        
        # Check if video should be a Short
        duration = get_video_duration(file_path)
        is_short = duration < 60
        
        # Prepare video metadata
        body = {
            'snippet': {
                'title': title,
                'description': description,
                'tags': tags,
                'categoryId': '22'  # People & Blogs
            },
            'status': {
                'privacyStatus': 'public'
            }
        }
        
        # Add Short-specific metadata
        if is_short:
            body['snippet']['description'] += "\n\n#Shorts"
        
        # Upload video
        media = MediaFileUpload(file_path, chunksize=-1, resumable=True)
        
        request = youtube.videos().insert(
            part=','.join(body.keys()),
            body=body,
            media_body=media
        )
        
        response = request.execute()
        video_id = response['id']
        watch_url = f"https://www.youtube.com/watch?v={video_id}"
        
        return YouTubeUploadResponse(
            success=True,
            video_id=video_id,
            watch_url=watch_url
        )
        
    except HttpError as e:
        error_details = json.loads(e.content.decode())
        return YouTubeUploadResponse(
            success=False,
            error=f"YouTube API error: {error_details.get('error', {}).get('message', str(e))}"
        )
    except Exception as e:
        return YouTubeUploadResponse(
            success=False,
            error=f"Upload failed: {str(e)}"
        )

async def upload_file_to_temporary_host(file_path: str) -> str:
    """
    Upload file to a temporary hosting service for Instagram API.
    This uses a simple file server approach - in production use AWS S3, Cloudinary, etc.
    """
    try:
        # For demo purposes, we'll use a simple approach
        # In production, implement proper file hosting

        # Try to use file hosting manager if available
        try:
            from file_hosting import file_hosting_manager
import utils.transport
import utils.session
            if file_hosting_manager.is_configured():
                return await file_hosting_manager.upload_file(file_path)
        except ImportError:
            pass

        # Fallback: Use a temporary hosting service (placeholder)
        # You should replace this with actual file hosting
        filename = os.path.basename(file_path)

        # For testing, we'll simulate a public URL
        # In production, upload to your CDN/server and return the real URL
        public_url = f"https://your-temp-host.com/uploads/{filename}"

        logger.warning("Using placeholder URL for Instagram upload. Please configure proper file hosting.")
        return public_url

    except Exception as e:
        logger.error(f"File hosting failed: {e}")
        raise


async def upload_to_instagram(file_path: str, caption: str) -> InstagramUploadResponse:
    """
    Upload video to Instagram as a Reel using Instagram Graph API.
    """
    try:
        access_token = os.getenv("INSTAGRAM_ACCESS_TOKEN")
        app_id = os.getenv("INSTAGRAM_APP_ID")
        user_id = os.getenv("INSTAGRAM_USER_ID")

        if not all([access_token, app_id]):
            return InstagramUploadResponse(
                success=False,
                error="Instagram credentials not configured (ACCESS_TOKEN, APP_ID required)"
            )

        # Get Instagram User ID if not provided
        if not user_id:
            async with httpx.AsyncClient(timeout=60.0) as client:
                # Get user info to find Instagram User ID
                me_response = await client.get(
                    f"https://graph.facebook.com/v18.0/me/accounts",
                    params={"access_token": access_token}
                )

                if me_response.status_code != 200:
                    return InstagramUploadResponse(
                        success=False,
                        error=f"Failed to get user info: {me_response.text}"
                    )

                accounts = me_response.json().get('data', [])
                if not accounts:
                    return InstagramUploadResponse(
                        success=False,
                        error="No Instagram Business accounts found"
                    )

                user_id = accounts[0]['id']  # Use first account

        # Step 1: Upload file to public hosting
        try:
            public_video_url = await upload_file_to_temporary_host(file_path)
        except Exception as e:
            return InstagramUploadResponse(
                success=False,
                error=f"File hosting failed: {str(e)}. Please configure AWS S3, Cloudinary, or custom hosting."
            )

        async with httpx.AsyncClient(timeout=120.0) as client:
            # Step 2: Create media container
            container_data = {
                'media_type': 'REELS',
                'video_url': public_video_url,
                'caption': caption,
                'access_token': access_token
            }

            create_response = await client.post(
                f"https://graph.facebook.com/v18.0/{user_id}/media",
                data=container_data
            )

            if create_response.status_code != 200:
                error_data = create_response.json() if create_response.headers.get('content-type', '').startswith('application/json') else create_response.text
                return InstagramUploadResponse(
                    success=False,
                    error=f"Failed to create media container: {error_data}"
                )

            creation_id = create_response.json().get('id')
            if not creation_id:
                return InstagramUploadResponse(
                    success=False,
                    error="No creation ID returned from Instagram API"
                )

            # Step 3: Wait a moment for processing
            await asyncio.sleep(2)

            # Step 4: Publish the media
            publish_data = {
                'creation_id': creation_id,
                'access_token': access_token
            }

            publish_response = await client.post(
                f"https://graph.facebook.com/v18.0/{user_id}/media_publish",
                data=publish_data
            )

            if publish_response.status_code != 200:
                error_data = publish_response.json() if publish_response.headers.get('content-type', '').startswith('application/json') else publish_response.text
                return InstagramUploadResponse(
                    success=False,
                    error=f"Failed to publish media: {error_data}"
                )

            result = publish_response.json()
            reel_id = result.get('id')

            if not reel_id:
                return InstagramUploadResponse(
                    success=False,
                    error="No reel ID returned from publish API"
                )

            # Get permalink
            permalink_response = await client.get(
                f"https://graph.facebook.com/v18.0/{reel_id}",
                params={
                    'fields': 'permalink',
                    'access_token': access_token
                }
            )

            permalink = None
            if permalink_response.status_code == 200:
                permalink_data = permalink_response.json()
                permalink = permalink_data.get('permalink')

            return InstagramUploadResponse(
                success=True,
                reel_id=reel_id,
                permalink=permalink or f"https://www.instagram.com/p/{reel_id}/"
            )

    except Exception as e:
        logger.error(f"Instagram upload failed: {e}")
        return InstagramUploadResponse(
            success=False,
            error=f"Instagram upload failed: {str(e)}"
        )

# FastAPI endpoints
@app.post("/upload/youtube", response_model=YouTubeUploadResponse)
async def upload_youtube_endpoint(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str = Form(""),
    tags: str = Form("")
):
    """Upload video to YouTube Shorts."""
    try:
        validate_file(file)
        temp_path = await save_temp_file(file)
        
        # Parse tags
        tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()] if tags else []
        
        # Upload to YouTube
        result = await upload_to_youtube(temp_path, title, description, tag_list)
        
        # Cleanup
        os.unlink(temp_path)
        os.rmdir(os.path.dirname(temp_path))
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        return YouTubeUploadResponse(success=False, error=str(e))

@app.post("/upload/instagram", response_model=InstagramUploadResponse)
async def upload_instagram_endpoint(
    file: UploadFile = File(...),
    caption: str = Form("")
):
    """Upload video to Instagram Reels."""
    try:
        validate_file(file)
        temp_path = await save_temp_file(file)
        
        # Upload to Instagram
        result = await upload_to_instagram(temp_path, caption)
        
        # Cleanup
        os.unlink(temp_path)
        os.rmdir(os.path.dirname(temp_path))
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        return InstagramUploadResponse(success=False, error=str(e))

# MCP Tool functions
@mcp.tool()
async def post_to_youtube(
    title: str,
    description: str,
    tags: List[str],
    video_path: str
) -> Dict[str, Any]:
    """
    Post a video to YouTube Shorts.
    
    Args:
        title: Video title
        description: Video description
        tags: List of tags for the video
        video_path: Path to the video file
    
    Returns:
        Dictionary with upload result
    """
    try:
        if not os.path.exists(video_path):
            return {"success": False, "error": "Video file not found"}
        
        result = await upload_to_youtube(video_path, title, description, tags)
        return result.dict()
        
    except Exception as e:
        return {"success": False, "error": str(e)}

@mcp.tool()
async def post_to_instagram(caption: str, video_path: str) -> Dict[str, Any]:
    """
    Post a video to Instagram Reels.
    
    Args:
        caption: Caption for the Reel
        video_path: Path to the video file
    
    Returns:
        Dictionary with upload result
    """
    try:
        if not os.path.exists(video_path):
            return {"success": False, "error": "Video file not found"}
        
        result = await upload_to_instagram(video_path, caption)
        return result.dict()
        
    except Exception as e:
        return {"success": False, "error": str(e)}

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "YouTube Shorts & Instagram Reels MCP Server"}

# Include MCP routes - handle FastMCP compatibility
try:
    # Try to mount MCP if compatible
    if hasattr(mcp, 'mount'):
        mcp.mount(app)
    else:
        logger.info("MCP tools registered but not mounted due to compatibility")
except Exception as e:
    logger.warning(f"FastMCP mount failed: {e}. MCP tools available but not mounted")

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    debug = os.getenv("DEBUG", "False").lower() == "true"

    print(f"Starting server on {host}:{port}")
    print(f"Debug mode: {debug}")
    print("API documentation will be available at: http://localhost:8000/docs")

    if debug:
        # Use string import for reload mode
        uvicorn.run(
            "main:app",
            host=host,
            port=port,
            reload=True,
            log_level="info"
        )
    else:
        # Use app directly for production
        uvicorn.run(
            app,
            host=host,
            port=port,
            log_level="info"
        )
