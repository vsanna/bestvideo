"""YouTube video list fetcher script

Fetches video list from YouTube channels using YouTube Data API v3
and saves in bestvideo application format.

Usage:
    python gen_video_list.py ponpoko
    python gen_video_list.py ponpoko --year 2025
    python gen_video_list.py pokopea_dreaming --format js

Environment Variables:
    YOUTUBE_API_KEY: YouTube Data API v3 API key (required)
"""

import logging
import os
from datetime import datetime
from typing import List, Optional

import requests
import typer
from entity import Playlist, YoutubeVideoItem
from utils import (
    getenv_or_error,
    write_to_js_file,
    write_to_json_file,
)

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
API_ENDPOINT = "https://youtube.googleapis.com/youtube/v3/playlistItems"
PART = "id,contentDetails,snippet,status"
YOUTUBE_API_KEY = getenv_or_error("YOUTUBE_API_KEY")

app = typer.Typer()


def _get_video_list(
    playlist: Playlist,
    published_after: Optional[str] = None,
    published_before: Optional[str] = None
) -> List[YoutubeVideoItem]:
    """Fetch videos from playlist

    Retrieves all videos from the specified playlist using YouTube Data API,
    handling pagination automatically.

    Args:
        playlist: Target playlist information
        published_after: Fetch only videos published after this datetime (RFC 3339 format)
        published_before: Fetch only videos published before this datetime (RFC 3339 format)

    Returns:
        List of fetched video items

    Raises:
        Exception: If API call fails
    """
    video_list: List[YoutubeVideoItem] = []
    page_token = ""
    total_fetched = 0

    logger.info(f"Starting data fetch from playlist '{playlist.player}' (ID: {playlist.playlist_id})")
    if published_after:
        logger.info(f"  Filter: After {published_after}")
    if published_before:
        logger.info(f"  Filter: Before {published_before}")

    while True:
        logger.info(f"Fetching page... (current: {total_fetched} items)")

        # Build API parameters
        params = {
            "part": PART,
            "playlistId": playlist.playlist_id,
            "key": YOUTUBE_API_KEY,
            "maxResults": 50  # Max items per page
        }

        if page_token:
            params["pageToken"] = page_token
        if published_after:
            params["publishedAfter"] = published_after
        if published_before:
            params["publishedBefore"] = published_before

        try:
            response = requests.get(
                API_ENDPOINT,
                params=params,
                headers={"Accept": "application/json"},
                timeout=30
            )
            response.raise_for_status()
        except requests.RequestException as e:
            logger.error(f"API call error: {e}")
            raise Exception(f"Failed to fetch data from YouTube API: {e}")

        data = response.json()
        total_fetched += len(data["items"])
        total_results = data["pageInfo"]["totalResults"]

        logger.info(
            f"Page fetched successfully: {len(data['items'])} items "
            f"(total: {total_fetched}/{total_results})"
        )

        video_list.extend([YoutubeVideoItem.from_response(item) for item in data["items"]])

        # Exit if no next page
        if "nextPageToken" not in data or data["nextPageToken"] is None:
            break
        else:
            page_token = data["nextPageToken"]

    logger.info(f"Fetch completed: {len(video_list)} items total")
    return video_list


@app.command()
def gen_video_list(
    target: str = typer.Argument(..., help="Target channel (ponpoko, emimiya, pokopea_dreaming, etc.)"),
    year: Optional[int] = typer.Option(None, help="Fetch only videos from specific year (e.g., 2025)"),
    format: str = typer.Option("json", help="Output format (json or js)"),
    output: Optional[str] = typer.Option(None, help="Output file path (auto-generated if not specified)"),
):
    """Fetch YouTube video list and save to file

    Retrieves video list from specified channel and saves in JSON or JavaScript format.

    Args:
        target: Target channel name
        year: Fetch only videos from this year if specified
        format: Output format (json or js)
        output: Output file path (auto-generated if omitted)

    Examples:
        python gen_video_list.py ponpoko
        python gen_video_list.py ponpoko --year 2025
        python gen_video_list.py pokopea_dreaming --format js
    """
    # Resolve playlist
    try:
        if target == "ponpoko":
            playlist = Playlist.PONPOKO
        elif target == "emimiya":
            playlist = Playlist.EMIMIYA
        elif target == "pokopea_dreaming":
            playlist = Playlist.POKOPEA_DREAMING
        else:
            logger.error(f"Unknown target: {target}")
            raise typer.BadParameter(
                f"Invalid target: {target}\n"
                f"Valid values: ponpoko, emimiya, pokopea_dreaming"
            )
    except AttributeError:
        logger.error(f"Playlist definition not found: {target}")
        raise

    logger.info(f"Target: {target}, Playlist: {playlist.player}")

    # Calculate date range if year is specified (filter on API side)
    published_after = None
    published_before = None
    if year:
        # RFC 3339 format: YYYY-MM-DDTHH:MM:SSZ
        published_after = f"{year}-01-01T00:00:00Z"
        published_before = f"{year}-12-31T23:59:59Z"
        logger.info(f"Fetching only videos from {year}")

    # Fetch video list (filtered on API side)
    try:
        video_list = _get_video_list(playlist, published_after, published_before)
    except Exception as e:
        logger.error(f"Video list fetch failed: {e}")
        raise typer.Exit(code=1)

    if not video_list:
        logger.warning("Fetched 0 videos")
        return

    # Determine output file path
    if output is None:
        base_dir = os.path.join(os.path.dirname(__file__), "..", "output", "video_json", playlist.player)
        if year:
            filename = f"video_list_{year}.{format}"
        else:
            filename = f"video_list.{format}"
        output_path = os.path.join(base_dir, filename)
    else:
        output_path = output

    # Save to file
    try:
        if format == "json":
            write_to_json_file(output_path, video_list)
        elif format == "js":
            var_name = "mainData" if "ponpoko" in target or "emimiya" in target else "dreamingData"
            write_to_js_file(output_path, video_list, var_name=var_name)
        else:
            logger.error(f"Unknown output format: {format}")
            raise typer.BadParameter(f"Invalid output format: {format}\nValid values: json, js")

        logger.info(f"✅ File saved successfully: {output_path}")
        logger.info(f"✅ Total {len(video_list)} video data items exported")
    except Exception as e:
        logger.error(f"File save error: {e}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
