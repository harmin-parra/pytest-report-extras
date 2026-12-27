import json
from typing import Optional
from . import Reporter
from .._mime import _Mime as Mime, get_allure_mime
from ..support import utils_extras as utils


class AllureReporter(Reporter):
    """ Reporter interface for Allure. """

    def add_comment(self, comment) -> None:
        # Not supported by Allure
        pass
    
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
        import allure
        try:
            allure.attach(image, name=comment, attachment_type=allure.attachment_type.PNG)
        except Exception as error:
            utils.log_error("Error adding screenshot to allure.", error)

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
        import allure
        allure_mime = get_allure_mime(Mime.get_mime(mime))
        try:
            if body is not None:
                if isinstance(body, list):
                    body = '\n'.join(body)
                if isinstance(body, dict):
                    body = json.dumps(body)
                allure.attach(body, name=comment, attachment_type=allure_mime)
            else:
                allure.attach.file(
                    source,
                    name=comment,
                    attachment_type=get_allure_mime(allure_mime),
                    extension=utils.get_file_extension(source)
                )
        except Exception as error:
            utils.log_error("Error adding attachment to allure.", error)
