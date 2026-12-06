import os
from pathlib import Path
from enum import StrEnum
from typing import Optional, Self


class Mime(StrEnum):
    """
    Enum to hold mime type values.
    """

    JSON = "application/json"
    XML = "application/xml"
    YAML = "application/yaml"
    MP3 = "audio/mpeg"
    OGA = "audio/ogg"
    BMP = "image/bmp"
    GIF = "image/gif"
    JPEG = "image/jpeg"
    PNG = "image/png"
    SVG = "image/svg+xml"
    IMAGE = "image/*"
    CSV = "text/csv"
    HTML = "text/html"
    TEXT = "text/plain"
    URI = "text/uri-list"
    MP4 = "video/mp4"
    OGV = "video/ogg"
    WEBM = "video/webm"
    UNSUPPORTED = "unsupported"

    @staticmethod
    def is_supported(mime: Optional[str]) -> bool:
        """ Whether a mime-type is supported by this plugin. """
        if mime == Mime.UNSUPPORTED:
            return False
        return mime in (
            Mime.JSON, Mime.XML, Mime.YAML,
            Mime.MP3, Mime.OGA,
            Mime.BMP, Mime.GIF, Mime.JPEG, Mime.PNG, Mime.SVG,
            Mime.CSV, Mime.HTML, Mime.TEXT, Mime.URI,
            Mime.MP4, Mime.OGV, Mime.WEBM
        )

    @staticmethod
    def is_unsupported(mime: Optional[str]) -> bool:
        """ Whether a mime-type is not supported by this plugin. """
        return not Mime.is_supported(mime)

    @staticmethod
    def get_extension(mime: Optional[str]) -> Optional[str]:
        """
        Returns the associated extension of a mime-type or filename.
        
        Args:
            mime: It can be a mime-type (e.g., text/html) or a filename (e.g., photo.jpg).
        """
        if mime in (None, Mime.URI):
            return None
        # mime is a mime-type
        match mime:
            case Mime.TEXT:
                return "txt"
            case Mime.OGA:
                return "oga"
            case Mime.OGV:
                return "ogv"
            case Mime.MP3:
                return "mp3"
            case Mime.SVG:
                return "svg"
        if Mime.is_supported(mime):
            return mime[mime.index('/') + 1:]
        else:
            # mime is a filename. Get the extension
            ext = Path(mime).suffix.lstrip('.').replace("yml", "yaml")
            return None if not ext else ext
        return None

    @staticmethod
    def is_image(mime: Optional[str]) -> bool:
        return mime is not None and mime.startswith("image/")

    @staticmethod
    def is_image_binary(mime: Optional[str]) -> bool:
        """ Whether the mime-type represents an image in binary format: png, mpeg, gif """
        return mime is not None and mime.startswith("image/") and not mime.startswith("image/svg")

    @staticmethod
    def is_video(mime: Optional[str]) -> bool:
        return mime is not None and mime.startswith("video/")

    @staticmethod
    def is_audio(mime: Optional[str]) -> bool:
        return mime is not None and mime.startswith("audio/")

    @staticmethod
    def is_multimedia(mime: Optional[str]) -> bool:
        return Mime.is_image(mime) or Mime.is_video(mime) or Mime.is_audio(mime)

    @staticmethod
    def is_not_image(mime: Optional[str]) -> bool:
        return not Mime.is_image(mime)

    @staticmethod
    def is_not_video(mime: Optional[str]) -> bool:
        return not Mime.is_video(mime)

    @staticmethod
    def is_not_audio(mime: Optional[str]) -> bool:
        return not Mime.is_audio(mime)

    @staticmethod
    def is_not_multimedia(mime: Optional[str]) -> bool:
        return not Mime.is_multimedia(mime)

    @classmethod
    def get_mime(cls, value: Optional[str]) -> Optional[Self]:
        """
        Returns a Mime enum.

        Args:
            value: Can be:
                - a mime-type (image/png)
                - an extension (xml)
                - a filename (/path/to/file.json).

        Returns:
            The Mime enum if the mime-type is supported,
            otherwise returns either None or Mime.UNKNOWN
        """
        if value is None or not isinstance(value, str):
            return None
        value = value.lower()
        # value is an extension
        if not any(char in value for char in ('.', '/', os.sep)):
            if value in ("text", "txt"):
                return cls("text/plain")
            if value == "svg":
                return cls("image/svg+xml")
            if value == "uri":
                return cls("text/uri-list")
            if value in ("json", "xml", "yaml"):
                return cls("application/" + value)
            if value == "yml":
                return cls("application/yaml")
            if value in ("bmp", "gif", "jpeg", "png"):
                return cls("image/" + value)
            if value in ("csv", "html", "plain"):
                return cls("text/" + value)
            if value in ("mp4", "ogv", "webm"):
                return cls("video/" + value)
            if value in ("mpeg", "oga"):
                return cls("audio/" + value)
            if value == "mp3":
                return cls("audio/mpeg")
            return Mime.UNSUPPORTED
        # value is a mime-type
        if '/' in value and '.' not in value:
            if value == "text/xml":
                return cls("application/xml")
            try:
                return cls(value)
            except ValueError:
                return Mime.UNSUPPORTED
        # mime is a filename
        return Mime.get_mime(Mime.get_extension(value))
