from .interface import Reporter
from .AllureStrategy import AllureReporter
from .PytestHtmlStrategy import PytestHtmlReporter
from ..support import utils_extras as utils


def get_report_strategies(owner) -> [Reporter]:
    reporters = []
    if owner.fx_html and utils.is_package_installed("pytest-html"):
        reporters.append(PytestHtmlReporter(owner))
    if owner.fx_allure and utils.is_package_installed("allure-pytest"):
        reporters.append(AllureReporter(None))
    return reporters
