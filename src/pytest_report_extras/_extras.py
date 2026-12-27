import sys
from typing import Literal, Optional
from ._mime import _Mime
from .mime import Mime
from .reporter import get_report_strategies
from .reporter.attachment import Attachment
from .support import utils_extras as utils
from .web_framework import get_web_framework_strategy
from .web_framework.interface import WebFramework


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
        self.comments: list[Optional[str]] = []
        #self.multimedia: list[Optional[str]] = []
        #self.sources: list[Optional[str]] = []
        self.attachments: list[Optional[Attachment]] = []
        self.target = None
        self.web_framework: Optional[WebFramework] = None
        self.fx_screenshots = screenshots
        self.fx_indent = indent
        self.fx_html = report_html
        self.fx_allure = report_allure
        self.last_screenshot = False
        self.Mime = Mime
        self.reporters = get_report_strategies(self)

    def __repr__(self) -> str:
        #source_list = self.sources if any(x is not None for x in self.sources) else []
        #multimedia_list = self.multimedia if any(x is not None for x in self.multimedia) else []
        attachment_list = self.attachments if any(x is not None for x in self.attachments) else []
        if not self.check_internal_state():
            print("Incoherent list lengths", file=sys.stderr)
        return f"{{comments: {self.comments}, attachments: {attachment_list}}}"

    def check_internal_state(self) -> bool:
        """ Verifies if the 'comments' and 'attachments' lists have the same length. """
        return len(self.comments) == len(self.attachments)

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
        if comment in (None, ''):
            utils.log_error("Empty test step will be ignored.")
            return
        comment = utils.escape_html(comment) if escape_html else comment
        for reporter in self.reporters:
            reporter.add_comment(comment)

    def screenshot(
        self,
        comment: str,
        target,
        full_page: bool = True,
        escape_html: bool = True
    ) -> None:
        """
        Adds a step with a screenshot to the report.

        Args:
            comment: The comment of the test step.
            target (WebDriver | WebElement | Page | Locator): The target of the screenshot.
            full_page: Whether to take a full-page screenshot.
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

        comment = utils.escape_html(comment) if escape_html else comment
        image = None
        if self.fx_screenshots == "all" or self.last_screenshot:
            try:
                image = self.web_framework.get_screenshot(target, full_page)
                for reporter in self.reporters:
                    reporter.add_screenshot(comment, image)
            except Exception as error:
                if not self.last_screenshot:
                    self.comments.append(comment)
                    self.attachments.append(Attachment(multimedia_src=utils.error_screenshot, mime=Mime.PNG))
                    utils.log_error("Error gathering screenshot", error)
                    return
                else:
                    self.comment("Error gathering last screenshot")
                    raise error
        else:
            self.web_framework.update_target(target)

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
        if body is None and source is None and comment in (None, ''):
            utils.log_error("Empty test step will be ignored.")
            return
        if body is not None and source is not None:
            utils.log_error("Attachment body and source cannot be simultaneously set")
            return
        comment = utils.escape_html(comment) if escape_html else comment
        _mime: Optional[_Mime] = None
        if mime is None:
            if body is not None:
                _mime = _Mime.TEXT
            else:
                _mime = _Mime.get_mime_from_filename(source)
        else:
            _mime = _Mime.get_mime(mime)
        for reporter in self.reporters:
            reporter.add_attachment(comment, body, source, _mime)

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
