from typing import Optional, Protocol
from .._mime import _Mime as Mime


class Reporter(Protocol):
    """ Interface to add steps to a test reporter. """

    def __init__(self, extras):
        self.owner = extras

    def add_comment(self, comment: str) -> None:
        """
        Add a step with a comment.

        Args:
            comment: The comment of the test step.
        """
        raise NotImplementedError("Method to be implemented by sub classes.")
    
    def add_screenshot(
        self,
        comment: str,
        image: bytes,
    ) -> None:
        """
        Add a step with comment, screenshot and the webpage source.

        Args:
            comment: The comment of the test step.
            image: The screenshot.
            websource: The webpage source (optional).
        """
        raise NotImplementedError("Method to be implemented by sub classes.")

    def add_attachment(
        self,
        comment: str,
        body: Optional[str | bytes | dict | list[str]] = None,
        source: Optional[str] = None,
        mime: Optional[Mime | str] = None,
        csv_delimiter: str = ','
    ) -> None:
        """
        Add a step with an attachment.
        The 'body' and 'source' parameters are exclusive.

        Args:
            comment: The comment of the test step.
            body: The content/body of the attachment.
                Can be of type 'dict' for JSON mime type.
                Can be of type 'list[str]' for URI_LIST mime type.
                Can be of type 'bytes' for a binary format body.
            source: The filepath of the source of the attachment.
            mime: The mime type or extension of the attachment.
            csv_delimiter: The delimiter for CSV documents.
        """
        raise NotImplementedError("Method to be implemented by sub classes.")
