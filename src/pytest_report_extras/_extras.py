import base64
import sys
from bs4 import BeautifulSoup
from typing import Literal, Optional
from .support import utils_extras as utils
from .attachment import Attachment
from .web_framework.interface import WebFramework
from .mime import Mime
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
        self.web_framework: WebFramework = None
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

    def screenshot(
        self,
        comment: str,
        target,
        full_page: bool = True,
        page_source: bool = False,
        escape_html: bool = True
    ) -> None:
        """
        Adds a step with a screenshot to the report.

        Args:
            comment: The comment of the test step.
            target (WebDriver | WebElement | Page | Locator): The target of the screenshot.
            full_page: Whether to take a full-page screenshot.
            page_source: Whether to include the page source. Overrides the global `sources` fixture.
            escape_html: Whether to escape HTML characters in the comment.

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
                    self.attachments.append(None)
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
            self.add_extra(comment, source, Attachment(image, None, Mime.PNG, None), escape_html)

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
        if self.fx_allure is None and self.fx_html is None:
            return
        if body is None and source is None and mime is None:
            if comment is not None:  # A comment alone
                attachment = Attachment(body="", mime=Mime.TEXT)
            else:
                attachment = None
        else:
            if body is not None and mime is None:
                attachment = Attachment(error="Mime is required for attachments with body")
            elif body is None and source is None and mime is not None:
                attachment = Attachment(error="Attachment body or source is None")
            else:
                mime = Mime.get_mime(source if mime is None else mime)
                attachment = self.build_attachment(body, source, mime, csv_delimiter)
        self.add_extra(comment, None, attachment, escape_html)

    def build_attachment(
        self,
        body: Optional[str | dict | list[str] | bytes] = None,
        source: Optional[str] = None,
        mime: Optional[str] = None,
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
            mime: The mime-type or extension of the attachment.
            csv_delimiter: The csv_delimiter for CSV documents.

        Returns:
            An attachment instance.
        """
        if source is not None:
            if mime == Mime.HTML or Mime.is_unsupported(mime):
                return Attachment.parse_source(source, mime, self)
            elif Mime.is_multimedia(mime) and mime != Mime.SVG:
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
        else:
            if mime == Mime.HTML or Mime.is_unsupported(mime):
                return Attachment.parse_body(body=body, mime=mime, report=self)
        if mime == Mime.SVG:
            return Attachment(body=body, source=source, mime=mime)
        return Attachment.parse_body(body, mime, self.fx_indent, csv_delimiter, self)

    def save_binary_data(self, data: Optional[bytes | str], mime: Optional[Mime]) -> Optional[str]:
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
        if data is None:
            return None
        if mime is None or Mime.is_not_multimedia(mime):
            utils.log_error("Invalid mime type '{mime}' for multimedia content:")
            return None

        link_multimedia = None
        data_str = None
        data_b64 = None
        extension = Mime.get_extension(mime)

        if isinstance(data, str):
            if mime == Mime.SVG:
                data_str = data
                data_b64 = data
            else:
                try:
                    data_str = data
                    data_b64 = base64.b64decode(data.encode())
                except Exception as error:
                    utils.log_error("Error decoding image/video/audio base64 string:", error)
                    return None
        else:
            try:
                data_b64 = data
                data_str = base64.b64encode(data).decode()
            except Exception as error:
                utils.log_error("Error encoding image/video/audio bytes:", error)
                return None

        if Mime.is_video(mime) or Mime.is_audio(mime):
            if Mime.is_video(mime):
                link_multimedia = utils.save_data_and_get_uri(self.fx_html, data_b64, extension, "videos")
            if Mime.is_audio(mime):
                link_multimedia = utils.save_data_and_get_uri(self.fx_html, data_b64, extension, "audio")
            return link_multimedia

        if Mime.is_image(mime):
            link_multimedia = utils.save_data_and_get_uri(self.fx_html, data_b64, extension, "images")

        return link_multimedia

    def save_text_data(self, source: Optional[str]) -> Optional[str]:
        """
        Saves a webpage source in <report_html>/sources folder
           and returns the filepath relative to the <report_html> folder.

        Args:
            source: The webpage source text.

        Returns:
            The uri of the saved file.
        """
        if source is None:
            return None

        link_source = utils.save_data_and_get_uri(self.fx_html, source, None, "sources")

        return link_source

    def copy_file(self, filepath: str, mime: Optional[Mime]) -> Optional[str]:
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
        if mime is None or Mime.is_not_multimedia(mime):
            utils.log_error(f"invalid mime type '{mime}' for multimedia file '{filepath}")
            return None

        extension = Mime.get_extension(mime)

        if Mime.is_video(mime):
            return utils.copy_file_and_get_uri(self.fx_html, filepath, extension, "videos")

        if Mime.is_audio(mime):
            return utils.copy_file_and_get_uri(self.fx_html, filepath, extension, "audio")

        if Mime.is_image(mime):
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
        Other types of files are saved in <report_html>/downloads folder.

        This method also calls the Allure plugin to add the test steps to its report.

        Args:
            comment: The comment of the test step.
            websource: The webpage source code.
            attachment: The attachment.
            escape_html: Whether to escape HTML characters in the comment.
        """
        link_multimedia = None
        link_source = None
        mime = attachment.mime if attachment is not None else None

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

        # Add extras to pytest-html report if pytest-html plugin is being used.
        if self.fx_html:
            comment_html = utils.escape_html(comment) if escape_html else comment
            if comment_html is None and attachment is None:
                utils.log_error("Empty test step will be ignored.", None)
                return
            if attachment is not None and Mime.is_multimedia(mime):
                error_msg = None
                if attachment.source is not None:
                    try:
                        link_multimedia = self.copy_file(attachment.source, mime)
                    except OSError as error:
                        error_msg = f"Error copying file {attachment.source}\n{error}"
                else:
                    try:
                        link_multimedia = self.save_binary_data(attachment.body, mime)
                        link_source = self.save_text_data(websource)
                    except OSError as error:
                        error_msg = f"Error saving data\n{error}"
                if error_msg is not None:
                    attachment = Attachment(error=error_msg)
                else:  # Cleanup of useless attachment's info
                    if Mime.is_video(mime):
                        attachment.body = None
                    if Mime.is_image_binary(mime):
                        attachment = None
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
        Returns the CSS class to apply to the comment table row of the pytest HTML report.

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
