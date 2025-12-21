"""Data model definitions

Provides data models for YouTube API responses and bestvideo application.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict


class Playlist(Enum):
    """YouTube channel playlist information

    How to find playlist ID:
    1. Get channel ID: https://support.google.com/youtube/answer/3250431
    2. Replace prefix: UC → UU

    Attributes:
        player: Player name (used for output filename)
        playlist_id: YouTube playlist ID
    """

    PONPOKO = ("ponpoko", "UU1EB8moGYdkoZQfWHjh7Ivw")
    PEANUTS_KUN = ("peanuts_kun", "UUmgWMQkenFc72QnYkdxdoKA")
    EMIMIYA = ("emimiya", "UU7nveTHQ4hYw8_xRrfeNUdw")
    POKOPEA_DREAMING = ("pokopeadreaming", "UUQwyG-OR_UnMOwr7Y17UQXQ")  # @pokopeadreaming

    def __init__(self, player: str, playlist_id: str):
        """
        Args:
            player: Player name
            playlist_id: YouTube playlist ID
        """
        self.player = player
        self.playlist_id = playlist_id


@dataclass
class Thumbnail:
    """YouTube video thumbnail information

    Attributes:
        url: Thumbnail image URL
        width: Image width in pixels
        height: Image height in pixels
    """

    url: str
    width: int
    height: int

    @classmethod
    def from_json(cls, json: Dict[str, Any]) -> "Thumbnail":
        """Create Thumbnail instance from JSON data

        Args:
            json: Thumbnail data from YouTube API response

        Returns:
            Thumbnail instance
        """
        return Thumbnail(
            url=str(json["url"]),
            width=int(json["width"]),
            height=int(json["height"])
        )


@dataclass
class YoutubeVideoItem:
    """YouTube video metadata

    Data model that holds video information retrieved from YouTube API.
    Can be converted to bestvideo application format.

    Attributes:
        title: Video title
        videoID: YouTube video ID
        publishedAt: Published date/time in ISO 8601 format
        position: Position in the playlist
        thumbnailHigh: High resolution thumbnail
        thumbnailMedium: Medium resolution thumbnail
        thumbnailDefault: Default thumbnail
    """

    title: str
    videoID: str
    publishedAt: str
    position: int
    thumbnailHigh: Thumbnail
    thumbnailMedium: Thumbnail
    thumbnailDefault: Thumbnail

    @classmethod
    def from_json(cls, json: Dict[str, Any]) -> "YoutubeVideoItem":
        """Restore instance from saved JSON data

        Args:
            json: Video data in saved JSON format

        Returns:
            YoutubeVideoItem instance
        """
        return YoutubeVideoItem(
            title=str(json["title"]),
            videoID=str(json["videoID"]),
            position=int(json["position"]),
            publishedAt=str(json["publishedAt"]),
            thumbnailHigh=Thumbnail.from_json(json["thumbnailHigh"]),
            thumbnailMedium=Thumbnail.from_json(json["thumbnailMedium"]),
            thumbnailDefault=Thumbnail.from_json(json["thumbnailDefault"]),
        )

    @classmethod
    def from_response(cls, item: Dict[str, Any]) -> "YoutubeVideoItem":
        """Create instance from YouTube API response

        Args:
            item: Response item from YouTube Data API v3 playlistItems.list

        Returns:
            YoutubeVideoItem instance
        """
        return YoutubeVideoItem(
            title=str(item["snippet"]["title"]),
            videoID=str(item["contentDetails"]["videoId"]),
            position=int(item["snippet"]["position"]),
            publishedAt=str(item["contentDetails"]["videoPublishedAt"]),
            thumbnailHigh=Thumbnail.from_json(item["snippet"]["thumbnails"]["high"]),
            thumbnailMedium=Thumbnail.from_json(item["snippet"]["thumbnails"]["medium"]),
            thumbnailDefault=Thumbnail.from_json(item["snippet"]["thumbnails"]["default"]),
        )

    def to_bestvideo_format(self) -> Dict[str, str]:
        """Convert to bestvideo format

        Format used as an element in JavaScript array embedded in HTML.

        Returns:
            Dictionary for bestvideo application
            {title, video, publishedAt, image}
        """
        return {
            "title": self.title,
            "video": f"https://www.youtube.com/watch?v={self.videoID}",
            "publishedAt": self.publishedAt,
            "image": self.thumbnailHigh.url
        }
