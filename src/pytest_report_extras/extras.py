from typing import Literal, Optional
from ._extras import _Extras
from .mime import Mime


class Extras:
    """
    Facade class to hide private methods of the _Extras class,
    which is the class implementing the 'report' fixture.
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
        self._extras = _Extras(screenshots, indent, report_html, report_allure)
        self.Mime = Mime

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
        self._extras.comment(comment, escape_html)

    def screenshot(
        self,
        comment: str,
        target=None,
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
        self._extras.screenshot(comment, target, full_page, escape_html, page_source)

    def attach(
        self,
        comment: str,
        body: str | bytes | dict | list[str] | None = None,
        source: str | None = None,
        mime: Mime | str | None = None,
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
        self._extras.attach(comment, body, source, mime, escape_html, csv_delimiter)
