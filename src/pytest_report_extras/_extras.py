import base64
import sys
from bs4 import BeautifulSoup
from typing import Literal, Optional
from .support import utils_extras as utils
from .attachment import Attachment
from .web_framework.interface import WebFramework
from .mime import Mime
from ._mime import _Mime
from .web_framework import get_web_framework_strategy


class _Extras:
    """
    Class to hold pytest-html 'extras' to be added for each test in the HTML report.
    The implementation of the 'report' fixture.
    """

    def __init__(
        self,
        screenshots: Literal["all", "last", "fail", "none"],
        indent: int,
        report_html: Optional[str],
        report_allure: Optional[str]
    ):
        """
        Args:
            screenshots: The screenshot strategy. Possible values: 'all' or 'last'.
            indent: The indent to use to format XML, JSON and YAML documents.
            report_html: The HTML report folder.
            report_allure: The Allure report folder.
        """
        self.comments: list[str] = []
        self.multimedia: list[Optional[str]] = []
        self.sources: list[Optional[str]] = []
        self.attachments: list[Optional[Attachment]] = []
        self.target = None
        self.web_framework: Optional[WebFramework] = None
        self.fx_screenshots = screenshots
        self.fx_indent = indent
        self.fx_html = report_html
        self.fx_allure = report_allure
        self.last_screenshot = False
        self.Mime = Mime

    def __repr__(self) -> str:
        source_list = self.sources if any(x is not None for x in self.sources) else []
        multimedia_list = self.multimedia if any(x is not None for x in self.multimedia) else []
        attachment_list = self.attachments if any(x is not None for x in self.attachments) else []
        if not self.check_internal_state():
            print("Incoherent list lengths", file=sys.stderr)
        return (
            f"{{id: {hex(id(self))}, comments: {self.comments}, attachments: {attachment_list}, "
            f"multimedia: {multimedia_list}, sources: {source_list}}}"
        )

    def check_internal_state(self) -> bool:
        """ Verifies if the comment, multimedia, page source and attachment lists have the same length. """
        return (
            len(self.sources) == len(self.attachments) ==
            len(self.multimedia) == len(self.comments)
        )

    def comment(
        self,
        comment: str,
        escape_html: bool = True
    ) -> None:
        """
        Adds a step with a comment to the report.

        Args:
            comment: The comment of the test step.
            escape_html: Whether to escape HTML characters in the comment.
        """
        if self.fx_allure is None and self.fx_html is None:
            return
        self.add_extra(comment, None, None, escape_html)

    def screenshot(
        self,
        comment: str,
        target,
        full_page: bool = True,
        escape_html: bool = True,
        page_source: bool = False
    ) -> None:
        """
        Adds a step with a screenshot to the report.

        Args:
            comment: The comment of the test step.
            target (WebDriver | WebElement | Page | Locator): The target of the screenshot.
            full_page: Whether to take a full-page screenshot.
            escape_html: Whether to escape HTML characters in the comment.
            page_source: Whether to include the webpage source.

        Raises:
            Exception: If the screenshot action raises an exception and self.last_screenshot = True.
        """
        if self.fx_allure is None and self.fx_html is None:
            return
        if self.web_framework is None:
            self.web_framework = get_web_framework_strategy(target)
        if self.web_framework is None:
            utils.log_error("The screenshot target is not an instance of WebDriver, WebElement, Page or Locator")

        image, source = None, None
        if self.fx_screenshots == "all" or self.last_screenshot:
            try:
                image, source = self.web_framework.get_screenshot(target, full_page, page_source)
            except Exception as error:
                if not self.last_screenshot:
                    self.comments.append(comment)
                    self.multimedia.append(utils.error_screenshot)
                    self.sources.append(None)
                    self.attachments.append(Attachment(None, None, _Mime.PNG, None))
                    utils.log_error("Error gathering screenshot", error)
                    return
                else:
                    self.add_extra("Error gathering last screenshot", None, None, escape_html)
                raise error
        else:
            self.web_framework.update_target(target)
        if image is None:  # A comment alone
            self.add_extra(comment, None, None, escape_html)
        else:
            self.add_extra(comment, source, Attachment(image, None, _Mime.PNG, None), escape_html)

    def attach(
        self,
        comment: str,
        body: Optional[str | bytes | dict | list[str]] = None,
        source: Optional[str] = None,
        mime: Optional[Mime | str] = None,
        escape_html: bool = True,
        csv_delimiter: str = ','
    ) -> None:
        """
        Adds a step with an attachment to the report.
        The 'body' and 'source' parameters are exclusive.

        Args:
            comment: The comment of the test step.
            body: The content/body of the attachment or the bytes of the screenshot.
                Can be of type 'dict' for JSON mime type.
                Can be of type 'list[str]' for uri-list mime type.
                Can be of type 'bytes' for image mime type.
            source: The filepath of the source of the attachment.
            mime: The mime type of the attachment.
            escape_html: Whether to escape HTML characters in the comment.
            csv_delimiter: The delimiter for CSV documents.
        """
        _mime: _Mime = None
        if self.fx_allure is None and self.fx_html is None:
            return
        if body is None and source is None:
            if comment is not None:  # A comment alone
                attachment = None
            else:
                attachment = Attachment(error="Attachment comment, body and source are None")
        elif body is not None and source is not None:
            attachment = Attachment(error="Attachment body and source cannot be simultaneously set")
        else:
            if mime is None:
                if body is not None:
                    _mime = _Mime.TEXT
                else:
                    _mime = _Mime.get_mime_from_filename(source)
            else:
                _mime = _Mime.get_mime(mime)
            attachment = self.build_attachment(body, source, _mime, csv_delimiter)
        self.add_extra(comment, None, attachment, escape_html)

    def build_attachment(
        self,
        body: Optional[str | dict | list[str] | bytes] = None,
        source: Optional[str] = None,
        mime: _Mime = None,
        csv_delimiter: str = ',',
    ) -> Attachment:
        """
        Creates an attachment from its body or source.

        Args:
            body: The content/body of the attachment or the bytes of the screenshot.
                Can be of type 'dict' for JSON mime type.
                Can be of type 'list[str]' for uri-list mime type.
                Can be of type 'bytes' for image mime type.
            source: The filepath of the source of the attachment.
            mime: The mime-type of the attachment.
            csv_delimiter: The csv_delimiter for CSV documents.

        Returns:
            An attachment instance.
        """
        if source is not None:
            if mime in (Mime.HTML, Mime.PDF) or not mime.is_supported():
                return Attachment.parse_source(source, mime, self)
            elif mime.is_multimedia() and mime != Mime.SVG:
                return Attachment(source=source, mime=mime)
            else:
                try:
                    f = open(source, 'r')
                    body = f.read()
                    f.close()
                except Exception as error:
                    error_msg = f"Error creating attachment from source {source}"
                    utils.log_error(error_msg, error)
                    return Attachment(error=f"{error_msg}\n{error}")
        else:  # body is not None
            return Attachment.parse_body(body=body, mime=mime, report=self)
        if mime == Mime.SVG:
            return Attachment(body=body, source=source, mime=mime)
        return Attachment.parse_body(body, mime, self.fx_indent, csv_delimiter, self)

    def save_multimedia_data(self, data: Optional[bytes | str], mime: _Mime) -> Optional[str]:
        """
        Saves multimedia data and returns the filepath relative to the <report_html> folder.
        Images are saved in <report_html>/images folder.
        Videos are saved in <report_html>/videos folder.
        Audios are saved in <report_html>/audio folder.

        Args:
            data (bytes | str): The data as bytes or base64 string.
            mime (Mime): The mime type of the data.

        Returns:
            The uri of the saved file.
        """
        if data is None: return None

        data_b64 = None
        extension = mime.extension

        if isinstance(data, str):
            if mime == Mime.SVG:
                data_b64 = data
            else:
                try:
                    data_b64 = base64.b64decode(data.encode())
                except Exception as error:
                    utils.log_error("Error decoding image/video/audio base64 string:", error)
                    raise ValueError(f"Error decoding multimedia base64 string\n{error}")
                    # return None
        else:
            try:
                data_b64 = data
            except Exception as error:
                utils.log_error("Error encoding image/video/audio bytes:", error)
                raise ValueError(f"Error decoding multimedia base64 bytes\n{error}")
                # return None

        if mime.is_video():
            return utils.save_data_and_get_uri(self.fx_html, data_b64, extension, "videos")
        if mime.is_audio():
            return utils.save_data_and_get_uri(self.fx_html, data_b64, extension, "audio")
        if mime.is_image():
            return utils.save_data_and_get_uri(self.fx_html, data_b64, extension, "images")

    def save_websource_data(self, source: Optional[str]) -> Optional[str]:
        """
        Saves a webpage source in <report_html>/sources folder
           and returns the filepath relative to the <report_html> folder.

        Args:
            source: The webpage source text.

        Returns:
            The uri of the saved file.
        """
        return utils.save_data_and_get_uri(self.fx_html, source, None, "sources")

    def copy_multimedia_file(self, filepath: str, mime: _Mime) -> str:
        """
        Copies a multimedia file and returns the filepath relative to the <report_html> folder.
        Image are copied into <report_html>/images folder.
        Video are copied into <report_html>/videos folder.
        Audio are copied into <report_html>/audio folder.

        Args:
            filepath: The filepath of the file to copy.
            mime: The mime type of the file

        Returns:
            The uri of the file copy.
        """
        extension = mime.extension
        if mime.is_video():
            return utils.copy_file_and_get_uri(self.fx_html, filepath, extension, "videos")
        if mime.is_audio():
            return utils.copy_file_and_get_uri(self.fx_html, filepath, extension, "audio")
        if mime.is_image():
            return utils.copy_file_and_get_uri(self.fx_html, filepath, extension, "images")

    def add_extra(
        self,
        comment: str,
        websource: Optional[str],
        attachment: Optional[Attachment],
        escape_html: bool
    ) -> None:
        """
        Adds the comment, webpage source and attachment to the lists of the 'report' fixture.

        Screenshots are stored in the attachment argument.
        Images are saved in <report_html>/images folder.
        Webpage sources are saved in <report_html>/sources folder.
        Videos are saved in <report_html>/videos folder.
        Audios are saved in <report_html>/audio folder.
        Other types of files are saved in <report_html>/attachments folder.

        This method also calls the Allure plugin to add the test steps to its report.

        Args:
            comment: The comment of the test step.
            websource: The webpage source code.
            attachment: The attachment.
            escape_html: Whether to escape HTML characters in the comment.
        """
        link_multimedia = None
        link_source = None
        mime = attachment.mime if attachment else None
        '''
        # Add extras to Allure report if allure-pytest plugin is being used.
        if self.fx_allure:
            comment_allure = BeautifulSoup(comment, 'html.parser').text if not escape_html else comment
            import allure
            if attachment is not None:
                try:
                    if attachment.body is not None:
                        allure.attach(attachment.body, name=comment_allure, attachment_type=mime)
                    elif attachment.source is not None:
                        allure.attach.file(attachment.source, name=comment_allure)
                    if websource is not None:
                        allure.attach(websource, name="page source", attachment_type=allure.attachment_type.TEXT)
                except Exception as err:
                    allure.attach(str(err), name="Error adding attachment", attachment_type=allure.attachment_type.TEXT)
            else:  # Comment alone
                allure.attach("", name=comment_allure, attachment_type=allure.attachment_type.TEXT)
        '''
        # Add extras to pytest-html report if pytest-html plugin is being used.
        if self.fx_html:
            comment_html = utils.escape_html(comment) if escape_html else comment
            if comment_html is None and attachment is None:
                utils.log_error("Empty test step will be ignored.", None)
                return
            if attachment and attachment.mime.is_multimedia():
                error_msg = None
                if attachment.source is not None:
                    try:
                        link_multimedia = self.copy_multimedia_file(attachment.source, attachment.mime)
                    except OSError as error:
                        error_msg = f"Error copying file {attachment.source}\n{error}"
                else:  # attachment.body is not None
                    try:
                        link_multimedia = self.save_multimedia_data(attachment.body, attachment.mime)
                        link_source = self.save_websource_data(websource)
                    except (OSError, ValueError) as error:
                        error_msg = f"Error saving data\n{error}"
                if error_msg is not None:
                    attachment = Attachment(error=error_msg)
            self.comments.append(comment_html)
            self.multimedia.append(link_multimedia)
            self.sources.append(link_source)
            self.attachments.append(attachment)

    def add_last_screenshot(
        self,
        comment: str
    ) -> bool:
        """
        Adds a step with the last screenshot to the report
        Returns whether the screenshot was successfully added.

        Args:
            comment: The comment of the test step.
        """
        # self.fx_screenshots = "all"
        if self.web_framework and self.web_framework.is_target_set():
            self.last_screenshot = True
            self.screenshot(
                comment,
                self.web_framework.get_target(),
                full_page=True
            )
            return True
        else:
            return False
