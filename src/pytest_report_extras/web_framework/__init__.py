from typing import Optional
from .interface import WebFramework
from .PlaywrightStrategy import PlaywrightStrategy
from .SeleniumStrategy import SeleniumStrategy
from ..support.utils_extras import is_package_installed


def get_web_framework_strategy(target) -> Optional[WebFramework]:
    """
    Return the Web Framework strategy according to the 'target' parameter.

    Args:
        target (WebDriver | WebElement | Page | Locator): The target of the web framework.

    Returns:
        The corresponding WebFramework strategy.
    """
    if is_package_installed("selenium"):
        from selenium.webdriver.remote.webdriver import WebDriver
        from selenium.webdriver.remote.webelement import WebElement
        if isinstance(target, (WebDriver, WebElement)):
            return SeleniumStrategy()

    if is_package_installed("playwright"):
        from playwright.sync_api import Page
        from playwright.sync_api import Locator
        if isinstance(target, (Page, Locator)):
            return PlaywrightStrategy()

    return None
