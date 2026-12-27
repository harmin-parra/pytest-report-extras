import base64
import csv
import io
import json
import re
import xml.dom.minidom as xdom
import yaml
from typing import Optional, Self
from .. import decorators
from .._mime import _Mime as Mime
from ..support import utils_extras as utils
from ..support.utils_markdown import markdown_to_html


class Attachment:
    """
    Class to represent attachments for pytest-html report.
    """

    def __init__(
        self,
        body: Optional[str] = None,
        mime: Optional[Mime] = None,
        multimedia_src: Optional[str] = None,
        inner_html: Optional[str] = None,
        iframe_src: Optional[str] = None,
        error: Optional[str | Exception] = None
    ):
        """
        Args:
            body: The content of the attachment.
            mime: The mime type.
            multimedia_src: The src attribute for the img, video and audio tags.
            inner_html: The inner_html displaying the attachment below the step comment.
                        Used for mime types: text/csv, text/uri-list and also for unsupported mime types.
            iframe_src: The src attribute for the iframe tag.
                        Used for mime types: text/html, text/md and application/pdf
            error: The error when parsing the attachment.
        """
        self.body = body
        self.mime = mime
        self.multimedia_src = multimedia_src
        self.inner_html = inner_html
        self.iframe_src = iframe_src
        self.error = None if error is None else str(error)

    @classmethod
    def parse_body(
        cls,
        body,
        mime: Mime,
        report_html: str,
        indent: int = 4,
        csv_delimiter=','
    ) -> Self:
        """
        Creates an attachment from a content/body.

        Args:
            body: The content/body of the attachment.
                Can be of type 'dict' for JSON mime type.
                Can be of type 'list[str]' for uri-list mime type.
                Can be of type 'bytes' for image mime type.
            mime: The mime type.
            report_html: The folder of the pytest-html report.
            indent: The indent for XML, JSON and YAML attachments.
            csv_delimiter: The csv_delimiter for CSV documents.

        Returns:
            An Attachment object representing the attachment.
        """
        if body in (None, ''):
            return cls(error="Attachment body is None or empty")
        if mime.is_image():
            return parse_image_content(body, mime, report_html)
        if mime.is_video():
            return parse_video_content(body, mime, report_html)
        if mime.is_audio():
            return parse_audio_content(body, mime, report_html)
        match mime:
            case Mime.JSON:
                return parse_json_content(body, indent)
            case Mime.XML:
                return parse_xml_content(body, indent)
            case Mime.YAML:
                return parse_yaml_content(body, indent)
            case Mime.CSV:
                return parse_csv_content(body, delimiter=csv_delimiter)
            case Mime.URI_LIST:
                return parse_uri_list_content(body)
            case Mime.HTML:
                return parse_html_content(body, report_html)
            case Mime.MARKDOWN:
                return parse_markdown_content(body, report_html)
            case Mime.TEXT:
                return parse_txt_content(body)
            case _:
                return parse_txt_content(body)

    @classmethod
    def parse_source(
        cls,
        source: str,
        mime: Mime,
        report_html: str,
        indent: int = 4
    ) -> Self:
        """
        Creates an attachment from a source file.

        Args:
            source: The filepath of the source.
            mime: The mime type.
            report_html: The folder of the pytest-html report.
            indent: The indent for XML, JSON and YAML attachments.

        Returns:
            An Attachment object representing the attachment.
        """
        if source in (None, ''):
            return cls(error="Attachment source is None or empty")
        error_msg = f"Error creating attachment from source: {source}"
        if mime in (Mime.HTML, Mime.PDF):
            try:
                iframe_src = utils.copy_file_and_get_uri(
                    report_html,
                    filepath=source,
                    extension="pdf" if mime == Mime.PDF else "html",
                    folder="attachments"
                )
                return Attachment(mime=mime, iframe_src=iframe_src)
            except OSError as error:
                return Attachment(error=f"{error_msg}\n{error}")
        elif mime.is_multimedia():
            try:
                link_multimedia = copy_multimedia_file(report_html, source, mime)
                if mime != Mime.SVG:
                    return Attachment(mime=mime, multimedia_src=link_multimedia)
                else:
                    body = utils.read_text_file(source)
                    return Attachment.parse_body(body, mime, report_html)
            except Exception as error:
                return Attachment(error=f"{error_msg}\n{error}")
        elif mime.is_supported():
            try:
                body = utils.read_text_file(source)
                return Attachment.parse_body(body, mime, report_html, indent)
            except Exception as error:
                utils.log_error(error_msg, error)
                return Attachment(error=f"{error_msg}\n{error}")
        else:
            # Build download link for files with unsupported mime types
            extension = utils.get_file_extension(source)
            if not extension:
                extension = mime.extension
            try:
                inner_html = decorators.decorate_uri(
                    utils.copy_file_and_get_uri(report_html, source, extension, "attachments")
                )
                return Attachment(mime=mime, inner_html=inner_html)
            except OSError as error:
                return Attachment(error=f"{error_msg}\n{error}")

    def __repr__(self) -> str:
        body_str = None
        if self.body:
            if isinstance(self.body, bytes):
                body_str = base64.b64encode(self.body).decode()
            else:
                body_str = self.body
            body_str = repr(body_str) if len(repr(body_str)) < 50 else repr(body_str)[:50] + "....'"
        inner_str = None
        if self.inner_html is not None:
            inner_str = repr(self.inner_html) if len(repr(self.inner_html)) < 65\
                else repr(self.inner_html)[:65] + "....'"
        iframe_str = None
        if self.iframe_src is not None:
            iframe_str = repr(self.iframe_src) if len(repr(self.iframe_src)) < 20\
                else repr(self.iframe_src)[:20] + "....'"
        error_str = None
        if self.error is not None:
            error_str = repr(self.error) if len(repr(self.error)) < 50 else repr(self.error)[:50] + "....'"

        parts = []
        if body_str is not None:
            parts.append(f"body: {body_str}")
        if self.mime is not None:
            parts.append(f"mime: {repr(self.mime)}")
        if iframe_str is not None:
            parts.append(f"iframe_src: {iframe_str}")
        if inner_str is not None:
            parts.append(f"inner_html: {inner_str}")
        if error_str is not None:
            parts.append(f"error: {error_str}")
        return "{" + ", ".join(parts) + "}"


def parse_txt_content(body: str) -> Attachment:
    """
    Returns an attachment object holding a string.
    """
    if not isinstance(body, str):
        error_msg = f"Error parsing text body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    return Attachment(body=body, mime=Mime.TEXT)


def parse_json_content(body: str | dict, indent: int = 4) -> Attachment:
    """
    Returns an attachment object with a string holding a JSON document.
    """
    if not isinstance(body, (str, dict)):
        error_msg = f"Error parsing JSON body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    try:
        body = json.loads(body) if isinstance(body, str) else body
        return Attachment(body=json.dumps(body, indent=indent), mime=Mime.JSON)
    except Exception as error:
        utils.log_error("Error formatting JSON:", error)
        return Attachment(body=str(body), mime=Mime.TEXT, error=f"Error formatting JSON:\n{error}")


def parse_xml_content(body: str, indent: int = 4) -> Attachment:
    """
    Returns an attachment object with a string holding an XML document.
    """
    if not isinstance(body, str):
        error_msg = f"Error parsing XML body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    try:
        result = (xdom.parseString(re.sub(r"\n\s+", '',  body).replace('\n', ''))
                  .toprettyxml(indent=" " * indent))
        result = '\n'.join(line for line in result.splitlines() if not re.match(r"^\s*<!--.*?-->\s*\n*$", line))
        return Attachment(body=result, mime=Mime.XML)
    except Exception as error:
        utils.log_error("Error formatting XML:", error)
        return Attachment(body=str(body), mime=Mime.TEXT, error=f"Error formatting XML:\n{error}")


def parse_yaml_content(body: str, indent: int = 4) -> Attachment:
    """
    Returns an attachment object with a string holding a YAML document.
    """
    if not isinstance(body, str):
        error_msg = f"Error parsing YAML body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    try:
        body = yaml.safe_load(body)
        return Attachment(body=yaml.dump(body, indent=indent), mime=Mime.YAML)
    except Exception as error:
        utils.log_error("Error formatting YAML:", error)
        return Attachment(body=str(body), mime=Mime.TEXT, error=f"Error formatting YAML:\n{error}")


def parse_csv_content(body: str, delimiter=',') -> Attachment:
    """
    Returns an attachment object with a string holding a CVS document.
    """
    if not isinstance(body, str):
        error_msg = f"Error parsing csv body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    try:
        f = io.StringIO(body)
        csv_reader = csv.reader(f, delimiter=delimiter)
        inner_html = "<table>"
        for row in csv_reader:
            inner_html += "<tr>"
            for cell in row:
                if csv_reader.line_num == 1:
                    inner_html += f"<th>{cell}</th>"
                else:
                    inner_html += f"<td>{cell}</td>"
            inner_html += "</tr>"
        inner_html += "</table>"
        return Attachment(mime=Mime.CSV, inner_html=inner_html)
    except Exception as error:
        utils.log_error("Error formatting CSV:", error)
        return Attachment(body=str(body), mime=Mime.TEXT, error=f"Error formatting CSV:\n{error}")


def parse_uri_list_content(body: str | list[str]) -> Attachment:
    """
    Returns an attachment object with an uri list.
    """
    if not isinstance(body, (str, list)):
        error_msg = f"Error parsing uri-list body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    try:
        uri_list = body.split('\n') if isinstance(body, str) else body
        inner_html = decorators.decorate_uri_list(uri_list)
        return Attachment(mime=Mime.URI_LIST, inner_html=inner_html)
    except Exception as error:
        utils.log_error("Error parsing uri list:", error)
        return Attachment(error=f"Error parsing uri list.\n{error}")


def parse_image_content(body: bytes | str, mime: Mime, report_html: str) -> Attachment:
    """
    Returns an attachment representing an image.
    """
    link_multimedia = None
    if not isinstance(body, (str, bytes)):
        error_msg = f"Error parsing image body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    if mime == Mime.SVG:
        if not isinstance(body, str):
            error_msg = f"Error parsing SVG image body of type {type(body)}"
            utils.log_error(error_msg)
            return Attachment(error=error_msg)
        if not utils.is_xml(body):
            error_msg = f"Error parsing SVG image body.\nThe body is not a valid XML document."
            utils.log_error(error_msg)
            return Attachment(error=error_msg)
        link_multimedia = save_multimedia_data(report_html, body, mime)
        return Attachment(inner_html=body, multimedia_src=link_multimedia, mime=mime)
    else:
        if isinstance(body, str):
            try:
                body = base64.b64decode(body)
            except Exception as error:
                utils.log_error("Error parsing image bytes:", error)
                return Attachment(error=f"Error parsing image bytes:\n{error}")
        link_multimedia = save_multimedia_data(report_html, body, mime)
        return Attachment(multimedia_src=link_multimedia, mime=mime)


def parse_video_content(body: bytes | str, mime: Mime, report_html: str) -> Attachment:
    """
    Returns an attachment object with bytes representing a video.
    """
    if not isinstance(body, (str, bytes)):
        error_msg = f"Error parsing video body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    if isinstance(body, str):
        try:
            body = base64.b64decode(body)
        except Exception as error:
            utils.log_error("Error parsing video bytes:", error)
            return Attachment(error=f"Error parsing video bytes:\n{error}")
    link_multimedia = save_multimedia_data(report_html, body, mime)
    return Attachment(multimedia_src=link_multimedia, mime=mime)


def parse_audio_content(body: bytes | str, mime: Mime, report_html: str) -> Attachment:
    """
    Returns an attachment object with bytes representing an audio.
    """
    if not isinstance(body, (str, bytes)):
        error_msg = f"Error parsing audio body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    if isinstance(body, str):
        try:
            body = base64.b64decode(body)
        except Exception as error:
            utils.log_error("Error parsing audio bytes:", error)
            return Attachment(error=f"Error parsing audio bytes:\n{error}")
    link_multimedia = save_multimedia_data(report_html, body, mime)
    return Attachment(multimedia_src=link_multimedia, mime=mime)


def parse_html_content(body: str, report_html: str) -> Attachment:
    """
    Returns an attachment object representing an HTML document.
    """
    if not isinstance(body, str):
        error_msg = f"Error parsing HTLM body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    iframe_src = None
    try:
        iframe_src = utils.save_data_and_get_uri(report_html, body, "html", "attachments")
        return Attachment(mime=Mime.HTML, iframe_src=iframe_src)
    except OSError as error:
        return Attachment(error=f"Error saving HTML attachment:\n{error}")


def parse_markdown_content(body: str, report_html: str) -> Attachment:
    """
    Returns an attachment object representing a markdown document.
    """
    if not isinstance(body, str):
        error_msg = f"Error parsing MD body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    iframe_src = None
    try:
        markdown_html = markdown_to_html(body)
        iframe_src = utils.save_data_and_get_uri(report_html, markdown_html, "html", "attachments")
        return Attachment(mime=Mime.HTML, iframe_src=iframe_src)
    except Exception as error:
        return Attachment(error=f"Error saving markdown attachment:\n{error}")


def save_multimedia_data(report_html: str, data: Optional[bytes | str], mime: Mime) -> Optional[str]:
    """
    Saves multimedia data and returns the filepath relative to the <report_html> folder.
    Images are saved in <report_html>/images folder.
    Videos are saved in <report_html>/videos folder.
    Audios are saved in <report_html>/audio folder.

    Args:
        report_html: The root folder of the pytest-html report.
        data (bytes | str): The data as bytes or base64 string.
        mime (Mime): The mime type of the data.

    Returns:
        The uri of the saved file.
    """
    if not isinstance(data, (str, bytes)):
        utils.log_error(f"Error saving multimedia body of type {type(data)}")
        raise ValueError(f"Error saving multimedia body of type {type(data)}")

    extension = mime.extension
    if mime.is_video():
        return utils.save_data_and_get_uri(report_html, data, extension, "videos")
    if mime.is_audio():
        return utils.save_data_and_get_uri(report_html, data, extension, "audio")
    if mime.is_image():
        return utils.save_data_and_get_uri(report_html, data, extension, "images")


def copy_multimedia_file(report_html: str, filepath: str, mime: Mime) -> str:
    """
    Copies a multimedia file and returns the filepath relative to the <report_html> folder.
    Image are copied into <report_html>/images folder.
    Video are copied into <report_html>/videos folder.
    Audio are copied into <report_html>/audio folder.

    Args:
        report_html: The root folder of the pytest-html report.
        filepath: The filepath of the file to copy.
        mime: The mime type of the file

    Returns:
        The uri of the file copy.
    """
    extension = mime.extension
    if mime.is_video():
        return utils.copy_file_and_get_uri(report_html, filepath, extension, "videos")
    if mime.is_audio():
        return utils.copy_file_and_get_uri(report_html, filepath, extension, "audio")
    if mime.is_image():
        return utils.copy_file_and_get_uri(report_html, filepath, extension, "images")
