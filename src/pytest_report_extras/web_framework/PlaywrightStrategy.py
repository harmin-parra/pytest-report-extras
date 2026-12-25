from typing import Optional
from .interface import WebFramework


class PlaywrightStrategy(WebFramework):
    """ Implementation of the WebFramework interface for Playwright. """

    def update_target(self, target) -> None:
        from playwright.sync_api import Page
        if isinstance(target, Page):
            self.target = target

    def get_screenshot(
        self,
        target,
        full_page: bool = True,
        page_source: bool = False,
    ) -> tuple[bytes, Optional[str]]:
        """
        Returns the screenshot in PNG format as bytes and the webpage source.

        Args:
            target (Page | Locator): The target of the screenshot.
            full_page: Whether to take a full-page screenshot if the target is an instance of Page.
            page_source: Whether to gather the webpage source.

        Returns:
            bytes: The image as bytes
            str: The webpage source if page_source is True.
        """
        from playwright.sync_api import Page

        image = None
        source = None

        if isinstance(target, Page):
            self.update_target(target)
            image = target.screenshot(full_page=full_page)
            if page_source:
                source = target.content()
        else:
            image = target.screenshot()

        return image, source
