import base64
from typing import Optional
from .interface import WebFramework


class SeleniumStrategy(WebFramework):
    """ Implementation of the WebFramework interface for Selenium. """

    def update_target(self, target)-> None:
        from selenium.webdriver.remote.webdriver import WebDriver
        if isinstance(target, WebDriver):
            self.target = target

    def get_screenshot(
        self,
        target,
        full_page: bool,
        page_source: bool
    ) -> tuple[bytes, Optional[str]]:
        """
        Returns the screenshot in PNG format as bytes and the webpage source.

        Args:
            target (WebDriver | WebElement): The target of the screenshot.
            full_page: Whether to take a full-page screenshot if the target is an instance of WebDriver.
            page_source: Whether to gather the webpage source.

        Returns:
            bytes: The image as bytes
            str: The webpage source if page_source is True.
        """
        from selenium.webdriver.chrome.webdriver import WebDriver as WebDriver_Chrome
        from selenium.webdriver.chromium.webdriver import ChromiumDriver as WebDriver_Chromium
        from selenium.webdriver.edge.webdriver import WebDriver as WebDriver_Edge
        from selenium.webdriver.remote.webelement import WebElement

        image = None
        source = None

        if isinstance(target, WebElement):
            image = target.screenshot_as_png
        else:
            self.target = target
            if full_page is True:
                if hasattr(target, "get_full_page_screenshot_as_png"):
                    image = target.get_full_page_screenshot_as_png()
                else:
                    if type(target) in (WebDriver_Chrome, WebDriver_Chromium, WebDriver_Edge):
                        try:
                            image = self._get_full_page_screenshot_chromium(target)
                        except Exception:
                            image = target.get_screenshot_as_png()
            else:
                image = target.get_screenshot_as_png()

            if page_source:
                source = target.page_source

        return image, source

    def _get_full_page_screenshot_chromium(self, driver) -> bytes:
        """ Returns the full-page screenshot in PNG format as bytes when using the Chromium WebDriver. """
        # get window size
        page_rect = driver.execute_cdp_cmd("Page.getLayoutMetrics", {})
        # parameters needed for full page screenshot
        # note we are setting the width and height of the viewport to screenshot, same as the site's content size
        screenshot_config = {
            "captureBeyondViewport": True,
            "fromSurface": True,
            "format": "png",
            "clip": {
                "x": 0,
                "y": 0,
                "width": page_rect["contentSize"]["width"],
                "height": page_rect["contentSize"]["height"],
                "scale": 1,
            },
        }
        # Dictionary with 1 key: data
        base_64_png = driver.execute_cdp_cmd("Page.captureScreenshot", screenshot_config)
        return base64.urlsafe_b64decode(base_64_png["data"])
