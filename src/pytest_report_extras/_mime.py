import os
from enum import Enum
from typing import Optional, Self
from .support.utils_extras import get_file_extension


class _Mime(Enum):
    """
    Class representing a mime type and its associated extension.
    """

    def __init__(self, mime_type: str, extension: str):
        self.mime_type = mime_type
        self.extension = extension

    def __repr__(self) -> str:
        return f"({self.mime_type}, {self.extension})"

    # The default Mime types

    # text mimes
    CSV = ("text/csv", "csv")
    HTML = ("text/html", "html")
    MARKDOWN = ("text/markdown", "md")
    TEXT = ("text/plain", "txt")
    TSV = ("text/tab-separated-values", "tsv")
    URI_LIST = ("text/uri-list", "uri")

    # application mimes
    JSON = ("application/json", "json")
    PCAP = ("application/vnd.tcpdump.pcap", "pcap")
    PDF = ("application/pdf", "pdf")
    XML = ("application/xml", "xml")
    YAML = ("application/yaml", "yaml")
    ZIP = ("application/zip", "zip")

    # image mimes
    BMP = ("image/bmp", "bmp")
    GIF = ("image/gif", "gif")
    JPEG = ("image/jpeg", "jpeg")
    JPG = ("image/jpeg", "jpg")
    PNG = ("image/png", "png")
    SVG = ("image/svg+xml", "svg")
    TIFF = ("image/tiff", "tiff")

    # video and audio mimes
    MP3 = ("audio/mpeg", "mp3")
    MP4 = ("video/mp4", "mp4")
    OGA = ("audio/ogg", "oga")
    OGV = ("video/ogg", "ogv")
    WEBM = ("video/webm", "webm")

    UNSUPPORTED = ("unsupported", "attach")

    @classmethod
    def get_mime_from_type(cls, mime_type: Optional[str]) -> Self:
        if mime_type in (None, '') or not isinstance(mime_type, str):
            return _Mime.UNSUPPORTED
        mime_type = cleanup_mime(mime_type)
        for elem in ALL_MIME:
            if elem.mime_type == mime_type:
                return elem
        return _Mime.UNSUPPORTED

    @classmethod
    def get_mime_from_extension(cls, extension: Optional[str]) -> Self:
        if extension in (None, '') or not isinstance(extension, str):
            return _Mime.UNSUPPORTED
        extension = cleanup_extension(extension)
        for elem in ALL_MIME:
            if elem.extension == extension:
                return elem
        return _Mime.UNSUPPORTED

    @classmethod
    def get_mime_from_filename(cls, filename: str) -> Self:
        extension = get_file_extension(filename)
        return _Mime.get_mime_from_extension(extension)

    @staticmethod
    def is_supported_mime_type(mime_type: Optional[str]) -> bool:
        """ Whether a mime-type is supported by pytest-html. """
        if mime_type in (None, '', _Mime.UNSUPPORTED.mime_type):
            return False
        mime_type = cleanup_mime(mime_type)
        for elem in PYTEST_MIME_LIST:
            if elem.mime_type == mime_type:
                return True
        return False

    @staticmethod
    def is_supported_extension(extension: Optional[str]) -> bool:
        """ Whether an extension is supported by pytest-html. """
        if extension in (None, ''):
            return False
        extension = cleanup_extension(extension)
        for elem in PYTEST_MIME_LIST:
            if elem.extension == extension:
                return True
        return False

    def is_supported(self) -> bool:
        """ Whether a mime-type is supported by pytest-html. """
        if self == _Mime.UNSUPPORTED:
            return False
        return self in PYTEST_MIME_LIST

    def is_image(self) -> bool:
        return self.mime_type.startswith("image/") and self != _Mime.TIFF

    def is_video(self) -> bool:
        return self.mime_type.startswith("video/")

    def is_audio(self) -> bool:
        return self.mime_type.startswith("audio/")

    def is_multimedia(self) -> bool:
        return self.is_image() or self.is_video() or self.is_audio()

    @classmethod
    def get_mime(cls, value: Optional[str | Self]) -> Optional[Self]:
        """
        Returns a Mime instance.

        Args:
            value: Can be:
                - a mime-type (ex: image/png)
                - an extension (ex: xml)
                - a Mime instance (ex: Mime.PDF)

        Returns:
            The corresponding Mime, or 'Mime.UNSUPPORTED' if the mime is not supported.
        """
        if value in (None, '') or not isinstance(value, (_Mime, str)):
            return _Mime.UNSUPPORTED
        if isinstance(value, _Mime):
            return value
        value = value.lower()
        if not any(char in value for char in ('.', '/', os.sep)):
            # value is an extension
            return _Mime.get_mime_from_extension(value)
        if '/' in value:
            # value is a mime-type
            return _Mime.get_mime_from_type(value)
        return _Mime.UNSUPPORTED


ALL_MIME: list[_Mime] = [
    _Mime.CSV, _Mime.HTML, _Mime.MARKDOWN, _Mime.TEXT, _Mime.TSV, _Mime.URI_LIST,
    _Mime.JSON, _Mime.PCAP, _Mime.PDF, _Mime.XML, _Mime.YAML, _Mime.ZIP,
    _Mime.BMP, _Mime.GIF, _Mime.JPEG, _Mime.JPG, _Mime.PNG, _Mime.SVG, _Mime.TIFF,
    _Mime.MP3, _Mime.MP4, _Mime.OGA, _Mime.OGV, _Mime.WEBM
]


PYTEST_MIME_LIST: list[_Mime] = [
    _Mime.CSV, _Mime.JSON, _Mime.HTML, _Mime.MARKDOWN,
    _Mime.TEXT, _Mime.URI_LIST, _Mime.XML, _Mime.YAML,
    _Mime.BMP, _Mime.GIF, _Mime.JPEG, _Mime.JPG, _Mime.PNG, _Mime.SVG,
    _Mime.MP3, _Mime.MP4, _Mime.OGA, _Mime.OGV, _Mime.WEBM,
    _Mime.PDF
]


def get_allure_mime(mime: _Mime) -> Optional[object]:
    if mime is None:
        return None
    import allure
    return getattr(allure.attachment_type, mime.name, None)


def cleanup_mime(value: str):
    if value == "image/tif":
        return "image/tiff"
    return value.replace("text/xml", "application/xml")


def cleanup_extension(value: str):
    if value == "tif":
        return "tiff"
    if value == "htm":
        return "html"
    return value.replace("yml", "yaml").replace("text", "txt").replace("uris", "uri").replace("urls", "uri")
