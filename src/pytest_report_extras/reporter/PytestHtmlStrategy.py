from typing import Optional
from . import Reporter
from .attachment import Attachment, save_multimedia_data
from .._mime import _Mime as Mime


class PytestHtmlReporter(Reporter):
    """ Reporter interface for Allure. """

    def add_comment(self, comment: str) -> None:
        self.owner.comments.append(comment)
        self.owner.attachments.append(None)
    
    def add_screenshot(
        self,
        comment: str,
        image: bytes,
    ) -> None:
        """
        Add a step with comment and screenshot.

        Args:
            comment: The comment of the test step.
            image: The screenshot.
        """
        link_multimedia = None
        attachment = None
        try:
            link_multimedia = save_multimedia_data(self.owner.fx_html, image, Mime.PNG)
            attachment = Attachment(multimedia_src=link_multimedia, mime=Mime.PNG)
        except OSError as error:
            error_msg = f"Error saving screenshot.\n{error}"
            attachment = Attachment(error=error_msg)
        finally:
            self.owner.comments.append(comment)
            self.owner.attachments.append(attachment)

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
        attachment = None
        if body is not None:
            attachment = Attachment.parse_body(body, mime, self.owner.fx_html, self.owner.fx_indent, csv_delimiter)
        else:
            attachment = Attachment.parse_source(source, mime, self.owner.fx_html, self.owner.fx_indent)
        self.owner.comments.append(comment)
        self.owner.attachments.append(attachment)
