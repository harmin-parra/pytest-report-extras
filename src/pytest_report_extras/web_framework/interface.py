from typing import Optional, Protocol


class WebFramework(Protocol):
    """ Interface to take screenshots with a web test automation framework. """

    def __init__(self):
        self.target = None

    def is_target_set(self) -> bool:
        """ Whether a WebDriver or Page object have been used before to take a screenshot. """
        return self.target is not None

    def get_target(self):
        """ Return the last WebDriver or Page object used before to take a screenshot. """
        return self.target;

    def update_target(self, target) -> None:
        """ Whether a WebDriver or Page object have been used before to take a screenshot. """
        pass

    def get_screenshot(
        self,
        target,
        full_page: bool = True,
        page_source: bool = False,
    ) -> tuple[bytes, Optional[str]]:
        """
        Returns the screenshot in PNG format as bytes and the webpage source.

        Args:
            target (WebDriver | WebElement | Page | Locator): The target of the screenshot.
            full_page: Whether to take a full-page screenshot if the target is an instance of WebDriver or Page.
            page_source: Whether to gather the webpage source.

        Returns:
            bytes: The image as bytes
            str: The webpage source if page_source is True.
        """
        pass
