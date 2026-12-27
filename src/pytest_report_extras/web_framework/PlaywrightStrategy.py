from typing import Optional
from .interface import WebFramework


class PlaywrightStrategy(WebFramework):
    """ Implementation of the WebFramework interface for Playwright. """

    def get_screenshot(
        self,
        target,
        full_page: bool = True
    ) -> tuple[bytes, Optional[str]]:
        """
        Returns the screenshot in PNG format as bytes and the webpage source.

        Args:
            target (Page | Locator): The target of the screenshot.
            full_page: Whether to take a full-page screenshot if the target is an instance of Page.

        Returns:
            bytes: The image as bytes.
        """
        from playwright.sync_api import Page

        image = None
        if isinstance(target, Page):
            self.update_target(target)
            image = target.screenshot(full_page=full_page)
        else:
            image = target.screenshot()
        return image
