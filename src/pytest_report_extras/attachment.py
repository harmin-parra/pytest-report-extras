import base64
import csv
import html
import io
import json
import re
import xml.dom.minidom as xdom
import yaml
from typing import Optional, Self
from . import decorators
from .support import utils_extras as utils
from .support.utils_markdown import markdown_to_html
from ._mime import _Mime as Mime


class Attachment:
    """
    Class to represent attachments.
    """

    def __init__(
        self,
        body: Optional[str | dict | list[str] | bytes] = None,
        source: Optional[str] = None,
        mime: Optional[Mime] = None,
        inner_html: Optional[str] = None,
        iframe_src: Optional[str] = None,
        error: str | Exception = None
    ):
        """
        Args:
            body: The content/body of the body.
                Can be of type 'dict' for JSON mime type.
                Can be of type 'list[str]' for uri-list mime type.
                Can be of type 'bytes' for image mime type.
            source: The filepath of the source.
            mime: The mime type.
            inner_html: The inner_html displaying the attachment in the pytest-html report.
                        Used for mime types: text/csv, text/uri-list and also for unsupported mime types.
            iframe_src: The src attribute for the iframe tag displaying the attachment in the pytest-html report.
                        Used for mime types: text/html, application/pdf
            error: The error when parsing the attachment.
        """
        self.body = body
        self.source = source
        self.mime = mime if error is None else Mime.TEXT
        self.inner_html = inner_html
        self.iframe_src = iframe_src
        self.error = None if error is None else html.escape(str(error))

    @classmethod
    def parse_body(
        cls,
        body: str | dict | list[str] | bytes,
        mime: Mime,
        indent: int = 4,
        csv_delimiter=',',
        report=None
    ) -> Self:
        """
        Creates an attachment from a content/body.

        Args:
            body: The content/body of the attachment.
                Can be of type 'dict' for JSON mime type.
                Can be of type 'list[str]' for uri-list mime type.
                Can be of type 'bytes' for image mime type.
            mime: The mime type.
            indent: The indent for XML, JSON and YAML attachments.
            csv_delimiter: The csv_delimiter for CSV documents.
            report: The Extras report instance.

        Returns:
            An Attachment object representing the attachment.
        """
        if body in (None, ''):
            return cls(error="Attachment body is None or empty")
        if mime.is_image():
            return _attachment_image(body, mime)
        if mime.is_video():
            return _attachment_video(body, mime)
        if mime.is_audio():
            return _attachment_audio(body, mime)
        match mime:
            case Mime.JSON:
                return _attachment_json(body, indent)
            case Mime.XML:
                return _attachment_xml(body, indent)
            case Mime.YAML:
                return _attachment_yaml(body, indent)
            case Mime.CSV:
                return _attachment_csv(body, delimiter=csv_delimiter)
            case Mime.URI_LIST:
                return _attachment_uri_list(body)
            case Mime.HTML:
                return _attachment_html(body, report)
            case Mime.MARKDOWN:
                return _attachment_markdown(body, report)
            case Mime.TEXT:
                return _attachment_txt(body)
            case _:
                return _attachment_txt(body)

    @classmethod
    def parse_source(
        cls,
        source: str,
        mime: Mime,
        report
    ) -> Self:
        """
        Creates an attachment from a source file.
        Meant to be used for files of mime type HTML, PDF or unsupported mime types by ptest-html.

        Args:
            source: The filepath of the source.
            mime: The mime type.
            report (extras.Extras): The Extras report instance.

        Returns:
            An Attachment object representing the attachment.
        """
        if source in (None, ''):
            return cls(error="Attachment source is None or empty")
        if not report.fx_html:
            return Attachment(source=source, mime=mime)
        error_msg = f"Error creating attachment from source: {source}"
        if mime in (Mime.HTML, Mime.PDF):
            # Create embedded <iframe> content
            try:
                iframe_src = utils.copy_file_and_get_uri(
                    report.fx_html,
                    filepath=source,
                    extension="pdf" if mime == Mime.PDF else "html",
                    folder="sources" if mime == Mime.HTML else "attachments"
                )
                return Attachment(source=source, mime=mime, iframe_src=iframe_src)
            except OSError as error:
                return Attachment(error=f"{error_msg}\n{error}")
        else:  # not mime.is_supported():
            # Build download link for files with unsupported mime types
            extension = utils.get_file_extension(source)
            if not extension:
                extension = mime.extension
            try:
                inner_html = decorators.decorate_uri(
                    utils.copy_file_and_get_uri(report.fx_html, source, extension, "attachments")
                )
                return Attachment(source=source, mime=mime, inner_html=inner_html)
            except OSError as error:
                return Attachment(error=f"{error_msg}\n{error}")

    def __repr__(self) -> str:
        if isinstance(self.body, bytes):
            body_str = base64.b64encode(self.body).decode()
        else:
            body_str = self.body
        if self.body is not None:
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
        if self.source is not None:
            parts.append(f"source: {repr(self.source)}")
        if self.mime is not None:
            parts.append(f"mime: {repr(self.mime)}")
        if iframe_str is not None:
            parts.append(f"iframe_src: {iframe_str}")
        if inner_str is not None:
            parts.append(f"inner_html: {inner_str}")
        if error_str is not None:
            parts.append(f"error: {error_str}")
        return "{" + ", ".join(parts) + "}"


def _attachment_json(body: str | dict, indent: int = 4) -> Attachment:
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


def _attachment_xml(body: str, indent: int = 4) -> Attachment:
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


def _attachment_yaml(body: str, indent: int = 4) -> Attachment:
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


def _attachment_txt(body: str) -> Attachment:
    """
    Returns an attachment object with a plain/body string.
    """
    if not isinstance(body, str):
        error_msg = f"Error parsing text body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    return Attachment(body=body, mime=Mime.TEXT)


def _attachment_csv(body: str, delimiter=',') -> Attachment:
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
        return Attachment(body=body, mime=Mime.CSV, inner_html=inner_html)
    except Exception as error:
        utils.log_error("Error formatting CSV:", error)
        return Attachment(body=str(body), mime=Mime.TEXT, error=f"Error formatting CSV:\n{error}")


def _attachment_uri_list(body: str | list[str]) -> Attachment:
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
        return Attachment(body=body, mime=Mime.URI_LIST, inner_html=inner_html)
    except Exception as error:
        utils.log_error("Error parsing uri list:", error)
        return Attachment(error=f"Error parsing uri list.\n{error}")


def _attachment_image(body: bytes | str, mime: Mime) -> Attachment:
    """
    Returns an attachment representing an image.
    """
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
    elif isinstance(body, str):
        try:
            body = base64.b64decode(body)
        except Exception as error:
            utils.log_error("Error parsing image bytes:", error)
            return Attachment(error=f"Error parsing image bytes.\n{error}")
    return Attachment(body=body, mime=mime)


def _attachment_video(body: bytes | str, mime: Mime) -> Attachment:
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
            return Attachment(error=f"Error parsing video bytes.\n{error}")
    return Attachment(body=body, mime=mime)


def _attachment_audio(body: bytes | str, mime: Mime) -> Attachment:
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
            return Attachment(error=f"Error parsing audio bytes.\n{error}")
    return Attachment(body=body, mime=mime)


def _attachment_html(body: str, report) -> Attachment:
    """
    Returns an attachment object representing an HTML document.
    """
    if not isinstance(body, str):
        error_msg = f"Error parsing HTLM body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    iframe_src = None
    if report.fx_html:
        try:
            iframe_src = utils.save_data_and_get_uri(report.fx_html, body, "html", "sources")
        except OSError as error:
            return Attachment(error=f"Error saving HTML attachment.\n{error}")
    return Attachment(body=body, mime=Mime.HTML, iframe_src=iframe_src)


def _attachment_markdown(body: str, report) -> Attachment:
    """
    Returns an attachment object representing a MARKDOWN document.
    """
    if not isinstance(body, str):
        error_msg = f"Error parsing MARKDOWN body of type {type(body)}"
        utils.log_error(error_msg)
        return Attachment(error=error_msg)
    iframe_src = None
    if report.fx_html:
        try:
            markdown_html = markdown_to_html(body)
            iframe_src = utils.save_data_and_get_uri(report.fx_html, markdown_html, "html", "sources")
        except Exception as error:
            return Attachment(error=f"Error saving MARKDOWN attachment.\n{error}")
    return Attachment(body=body, mime=Mime.HTML, iframe_src=iframe_src)
