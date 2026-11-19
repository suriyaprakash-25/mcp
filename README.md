# YouTube Shorts & Instagram Reels Upload Server (MCP)

A small FastAPI service that publishes a video to YouTube Shorts or Instagram Reels from a single API call, with the same upload logic also registered as MCP (Model Context Protocol) tools for AI agents.

## Overview

Posting the same short-form video to several platforms usually means opening each app and uploading by hand. This project wraps the YouTube Data API v3 and the Instagram Graph API behind two simple HTTP endpoints, so that a script, an automation pipeline or an AI agent can post a clip by sending the file and its metadata.

It is a personal prototype built in a single file ([`main.py`](main.py)). The YouTube path is complete; the Instagram path depends on a public file host that is not implemented yet (see [Limitations](#limitations-and-roadmap)).

## Key features

- **YouTube upload**: `POST /upload/youtube` uploads a video with title, description and tags through the YouTube Data API v3 (resumable upload, public privacy status, category 22).
- **Automatic Shorts tagging**: the video duration is read with `ffprobe`; clips shorter than 60 seconds get `#Shorts` appended to the description.
- **OAuth token refresh**: YouTube credentials are rebuilt from the stored access and refresh tokens and refreshed before each upload.
- **Instagram Reels flow**: `POST /upload/instagram` implements the Graph API sequence (create `REELS` media container, publish it, fetch the permalink). It can discover the Instagram account ID from `/me/accounts` when `INSTAGRAM_USER_ID` is not set.
- **File validation**: extension allow-list and maximum size, both configurable through environment variables.
- **MCP tools**: `post_to_youtube` and `post_to_instagram` are registered with [FastMCP](https://github.com/jlowin/fastmcp) and accept a local file path instead of an upload.
- **Health check**: `GET /health`.

## Architecture

```mermaid
flowchart LR
    Client["HTTP client / script"] -->|"multipart upload"| API["FastAPI app (main.py)"]
    Agent["AI agent"] -.->|"MCP tool call"| MCP["FastMCP tools"]
    API --> Val["Validation + temp file"]
    MCP --> YT
    MCP --> IG
    Val --> YT["upload_to_youtube"]
    Val --> IG["upload_to_instagram"]
    YT --> FF["ffprobe (duration)"]
    YT -->|"OAuth 2.0"| YTAPI["YouTube Data API v3"]
    IG --> Host["Public file host (placeholder)"]
    IG -->|"access token"| IGAPI["Instagram Graph API v18.0"]
```

| Component | Role |
|---|---|
| FastAPI app | Exposes the REST endpoints, CORS, request validation and temporary file handling. |
| FastMCP tools | Wrap the same upload functions for agent use; they take a path to a video already on disk. |
| `upload_to_youtube` | Refreshes OAuth credentials, detects Shorts via `ffprobe`, uploads with `google-api-python-client`. |
| `upload_to_instagram` | Gets a public URL for the video, creates and publishes a Reels container with `httpx`, then reads the permalink. |
| File host | Instagram fetches videos from a public URL. The code tries an optional `file_hosting` module and otherwise returns a placeholder URL. |

## How it works

1. The client sends `multipart/form-data` with the video and metadata.
2. `validate_file` checks the extension against `ALLOWED_VIDEO_EXTENSIONS` and the size against `MAX_FILE_SIZE_MB` (HTTP 400 or 413 on failure).
3. The file is written to a temporary directory with `aiofiles`.
4. **YouTube**: credentials are refreshed, `ffprobe` measures the duration (falling back to an estimate if `ffprobe` is missing), `#Shorts` is added for clips under 60 s, and `videos().insert` uploads the file. The response contains the video ID and watch URL.
5. **Instagram**: the video URL is obtained from the file host, a `REELS` container is created at `/{user_id}/media`, the service waits briefly, publishes via `/{user_id}/media_publish` and fetches the permalink.
6. The temporary file is deleted and a JSON result is returned. Errors from the platforms are returned as `{"success": false, "error": "..."}`.

## Tech stack

| Layer | Technologies |
|---|---|
| Language | Python 3 |
| Web framework | FastAPI, Uvicorn, python-multipart |
| Agent interface | FastMCP |
| YouTube | google-api-python-client, google-auth, google-auth-oauthlib |
| Instagram | httpx (Graph API v18.0) |
| Utilities | python-dotenv, aiofiles, pydantic, ffprobe (FFmpeg, optional) |

## Project structure

```text
mcp/
├── main.py               # FastAPI app, upload logic, MCP tool registration
├── requirements.txt      # Python dependencies
├── .env.example          # Configuration template
├── test_basic.py         # Smoke tests against a running server (health, validation)
└── test_real_upload.py   # Manual end-to-end upload test with a real video file
```

## Getting started

### Prerequisites

- Python 3.9 or newer
- FFmpeg (for `ffprobe`) on your `PATH`, recommended for accurate Shorts detection
- A Google Cloud project with **YouTube Data API v3** enabled and OAuth 2.0 credentials with the `youtube.upload` scope
- For Instagram: a Meta developer app with the Instagram Graph API and an Instagram Business or Creator account linked to a Facebook Page

### Installation

```bash
git clone https://github.com/suriyaprakash-25/mcp.git
cd mcp
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then fill in your own credentials
```

### Environment variables

Variables read by [`main.py`](main.py):

| Variable | Purpose |
|---|---|
| `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` | Google OAuth client |
| `YOUTUBE_ACCESS_TOKEN`, `YOUTUBE_REFRESH_TOKEN` | OAuth tokens with the `youtube.upload` scope (for example from the OAuth 2.0 Playground) |
| `INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_APP_ID` | Graph API credentials (required for Instagram) |
| `INSTAGRAM_USER_ID` | Instagram account ID (optional; discovered from `/me/accounts` if empty) |
| `HOST`, `PORT` | Bind address (default `0.0.0.0:8000`) |
| `DEBUG` | `true` runs Uvicorn with auto-reload |
| `LOG_LEVEL` | Python logging level (default `INFO`) |
| `MAX_FILE_SIZE_MB` | Upload size limit (default `100`) |
| `ALLOWED_VIDEO_EXTENSIONS` | Comma-separated extension allow-list |

[`.env.example`](.env.example) also lists AWS S3, Cloudinary, custom host, rate-limit and CORS settings. These are placeholders for planned features and are not read by the current code.

### Run

```bash
python main.py
```

Interactive API docs are then available at `http://localhost:8000/docs`.

### Tests

Both scripts call a running server over HTTP, so start the server first.

```bash
python test_basic.py        # health check, file-type rejection, upload error paths
python test_real_upload.py  # real upload; set VIDEO_FILE in the script to a local video
```

## API usage

```bash
# Health
curl http://localhost:8000/health

# YouTube Shorts
curl -X POST http://localhost:8000/upload/youtube \
  -F "file=@clip.mp4" \
  -F "title=My first Short" \
  -F "description=Uploaded through the API" \
  -F "tags=shorts,demo"

# Instagram Reels
curl -X POST http://localhost:8000/upload/instagram \
  -F "file=@clip.mp4" \
  -F "caption=New reel #demo"
```

Response shapes (from the Pydantic models in `main.py`):

```json
{ "success": true, "video_id": "<id>", "watch_url": "https://www.youtube.com/watch?v=<id>" }
{ "success": true, "reel_id": "<id>", "permalink": "https://www.instagram.com/..." }
{ "success": false, "error": "YouTube API error: ..." }
```

MCP tools (same logic, local file path instead of upload):

```python
post_to_youtube(title: str, description: str, tags: list[str], video_path: str)
post_to_instagram(caption: str, video_path: str)
```

## Limitations and roadmap

- **Instagram needs a real file host.** `upload_file_to_temporary_host` imports an optional `file_hosting` module that is not in the repository, so it falls back to a placeholder URL and Instagram will reject the container. Implementing S3 or Cloudinary upload (the variables are already in `.env.example`) is the next step.
- **MCP transport.** The tools are registered with FastMCP, but the code only tries `mcp.mount(app)` and logs a warning if that is not supported by the installed FastMCP version. There is no standalone `mcp.run()` entry point, so exposing the tools to an MCP client may need a small change depending on the FastMCP version.
- Uploads are always `public`; there is no privacy or scheduling option.
- Rate limiting and configurable CORS origins are not implemented (CORS currently allows all origins).
- Tests are manual scripts against a live server, not an automated test suite.

## Author

Built by [Suriyaprakash](https://github.com/suriyaprakash-25)
