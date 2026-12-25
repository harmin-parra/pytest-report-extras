from ._mime import _Mime


class Mime:
    """
    Facade class to hide private methods of the _Mime class,
    which is the class representing a mime type and its associated extension.
    """
    # The default Mime types

    # text mimes
    CSV = _Mime.CSV
    HTML = _Mime.HTML
    MARKDOWN = _Mime.MARKDOWN
    TEXT = _Mime.TEXT
    TSV = _Mime.TSV
    URI_LIST = _Mime.URI_LIST

    # application mimes
    JSON = _Mime.JSON
    PCAP = _Mime.PCAP
    PDF = _Mime.PDF
    XML = _Mime.XML
    YAML = _Mime.YAML
    ZIP = _Mime.ZIP

    # image mimes
    BMP = _Mime.BMP
    GIF = _Mime.GIF
    JPEG = _Mime.JPEG
    JPG = _Mime.JPG
    PNG = _Mime.PNG
    SVG = _Mime.SVG
    TIFF = _Mime.TIFF

    # video and audio mimes
    MP3 = _Mime.MP3
    MP4 = _Mime.MP4
    OGA = _Mime.OGA
    OGV = _Mime.OGV
    WEBM = _Mime.WEBM

    UNSUPPORTED = _Mime.UNSUPPORTED
