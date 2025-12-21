"""Utility functions

Provides helper functions for file I/O, environment variables, data filtering, etc.
"""

import json
import os
from datetime import datetime
from typing import Any, List, Optional

from entity import YoutubeVideoItem


def getenv_or_error(key: str) -> str:
    """Get environment variable or raise error if not set

    Args:
        key: Environment variable name

    Returns:
        Environment variable value

    Raises:
        BaseException: If environment variable is not set
    """
    val = os.getenv(key)
    if val is None:
        raise BaseException(f"Required environment variable ({key}) is not set")
    return val


def get_unixtime(video: YoutubeVideoItem) -> int:
    """Convert video published date to Unix timestamp

    Args:
        video: YouTube video item

    Returns:
        Unix timestamp in seconds
    """
    return int(datetime.strptime(video.publishedAt, "%Y-%m-%dT%H:%M:%SZ").timestamp())


def filter_by_year(videos: List[YoutubeVideoItem], year: int) -> List[YoutubeVideoItem]:
    """Filter videos by specified year

    Args:
        videos: List of videos
        year: Year to filter (e.g., 2025)

    Returns:
        List of videos published in the specified year
    """
    filtered = []
    for video in videos:
        try:
            dt = datetime.strptime(video.publishedAt, "%Y-%m-%dT%H:%M:%SZ")
            if dt.year == year:
                filtered.append(video)
        except ValueError:
            # Skip if parse fails
            continue
    return filtered


def filter_by_date_range(
    videos: List[YoutubeVideoItem],
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
) -> List[YoutubeVideoItem]:
    """Filter videos by date range

    Args:
        videos: List of videos
        start_date: Start date (from this date onward). No limit if None
        end_date: End date (up to this date). No limit if None

    Returns:
        List of videos published within the specified date range
    """
    filtered = []
    for video in videos:
        try:
            dt = datetime.strptime(video.publishedAt, "%Y-%m-%dT%H:%M:%SZ")

            if start_date and dt < start_date:
                continue
            if end_date and dt > end_date:
                continue

            filtered.append(video)
        except ValueError:
            # Skip if parse fails
            continue
    return filtered


def write_to_json_file(file_path: str, items: List[Any]) -> None:
    """Save object list as JSON file

    Args:
        file_path: Output file path
        items: List of objects to save
    """
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    content = json.dumps(
        items,
        ensure_ascii=False,
        indent=2,
        default=lambda o: o.__dict__ if hasattr(o, "__dict__") else str(o)
    )
    with open(file_path, mode="w", encoding="utf-8") as file:
        file.write(content)


def write_to_js_file(file_path: str, items: List[YoutubeVideoItem], var_name: str = "data") -> None:
    """Save video list as JavaScript array file

    Outputs in a format that can be directly pasted into bestvideo HTML files.

    Args:
        file_path: Output file path
        items: List of YouTube video items
        var_name: JavaScript variable name (default: "data")
    """
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    # Convert to bestvideo format
    bestvideo_data = [item.to_bestvideo_format() for item in items]

    # Format as JavaScript array
    content = f"const {var_name} = {json.dumps(bestvideo_data, ensure_ascii=False, indent=4)};\n"

    with open(file_path, mode="w", encoding="utf-8") as file:
        file.write(content)
