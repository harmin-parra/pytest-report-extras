import importlib.util
import pathlib
import pytest
import sys
from . import decorators, markers
from .extras import Extras, _Extras
from .status import Status
from .support import utils_pytest_hooks as utils
from .support.utils_extras import is_package_installed


#
# Definition of test options
#
def pytest_addoption(parser):
    parser.addini(
        "extras_screenshots",
        type="string",
        default="all",
        help="The screenshots to include in the report. Accepted values: all, last, fail, none"
    )
    parser.addini(
        "extras_attachment_indent",
        type="int",
        default=4,
        help="The indent to use for attachments. Accepted value: a positive integer",
    )
    parser.addini(
        "extras_issue_link_pattern",
        type="string",
        default=None,
        help="The issue link pattern. Example: https://bugtracker.com/issues/{}",
    )
    parser.addini(
        "extras_tms_link_pattern",
        type="string",
        default=None,
        help="The test case link pattern. Example: https://tms.com/tests/{}",
    )
    parser.addini(
        "extras_links_column",
        type="string",
        default="all",
        help="The links type to show in the links columns. Accepted values: all, issue, tms, link, none",
    )
    parser.addini(
        "extras_title",
        type="string",
        default="Test Report",
        help="The test report title",
    )
    parser.addini(
        "extras_exception_verbosity",
        type="string",
        default="long",
        help="Verbosity level to display exception data. Accepted values: short, long",
    )


#
# Auxiliary functions to read CLI and INI options
#
def _fx_screenshots(config):
    """ The screenshot strategy """
    value = config.getini("extras_screenshots")
    return value if value in ("all", "last", "fail", "none") else "all"


def _fx_html(config):
    """ The folder storing the pytest-html report """
    return utils.get_folder(config.getoption("--html", default=None))


def _fx_single_page(config):
    """ Whether to generate a single HTML page for pytest-html report """
    return config.getoption("--self-contained-html", default=False)


def _fx_allure(config):
    """ The folder storing the allure report """
    return config.getoption("--alluredir", default=None)


def _fx_indent(config):
    """ The indent to use for attachments. """
    return config.getini("extras_attachment_indent")


def _fx_exception_verbosity(config):
    """ Verbosity level to display exception data. """
    value = config.getini("extras_exception_verbosity")
    return value if value in ("short", "long") else "short"


#
# Test fixture
#
@pytest.fixture(scope="function")
def report(request):
    return Extras(
        _fx_screenshots(request.config),
        _fx_indent(request.config),
        _fx_html(request.config),
        _fx_allure(request.config)
    )


#
# Pytest Hooks
#
@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    """
    Add markers and default CSS style file.
    """
    # Add markers
    config.addinivalue_line("markers", "issue(keys, icon): The list of issue keys to add as issue links")
    config.addinivalue_line("markers", "tms(keys, icon): The list of test case keys to add as tms links")
    config.addinivalue_line("markers", "link(url, text, icon): The url to add as web link")

    # Add default CSS file
    config_css = config.getoption("--css", default=[])
    resources_path = pathlib.Path(__file__).parent.joinpath("resources")
    style_css = pathlib.Path(resources_path, "style.css")
    if style_css.is_file():
        config_css.insert(0, style_css)


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session):
    """ Create report assets. """
    config = session.config
    fx_html = _fx_html(config)
    if fx_html is not None:
        utils.create_assets(fx_html)
    """ Verify incompatible modules """
    if is_package_installed("allure-pytest-bdd"):
        message = (
            "\n'allure-pytest-bdd' module is not supported by pytest-report-extras.\n"
            "Please uninstall it and install 'allure-pytest' instead.\n"
        )
        print(message, file=sys.stderr)


@pytest.hookimpl()
def pytest_sessionfinish(session, exitstatus):
    """ delete empty report subfolders. """
    config = session.config
    fx_html = _fx_html(config)
    fx_allure = _fx_allure(config)
    fx_single_page = _fx_single_page(config)
    utils.delete_empty_subfolders(fx_html)
    utils.check_options(fx_html, fx_allure, fx_single_page)


def pytest_collection_modifyitems(config, items):
    """ Add 'report' fixture for pytest-bdd tests. """
    fx_html = _fx_html(config)
    if (
        config.pluginmanager.has_plugin("pytest-bdd") and
        config.pluginmanager.has_plugin("html") and
        fx_html is not None
    ):
        for item in items:
            if (
                "_pytest_bdd_example" in item.fixturenames and
                "report" not in item.fixturenames
            ):
                item.fixturenames.append("report")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    Complete pytest-html report with extras.
    """
    outcome = yield

    fx_allure = _fx_allure(item.config)
    fx_html = _fx_html(item.config)
    fx_issue_link_pattern = item.config.getini("extras_issue_link_pattern")
    fx_links_column = item.config.getini("extras_links_column")
    fx_screenshots = _fx_screenshots(item.config)
    fx_tms_link_pattern = item.config.getini("extras_tms_link_pattern")
    fx_exception_verbosity = item.config.getini("extras_exception_verbosity")

    pytest_html = item.config.pluginmanager.get_plugin("html")
    report = outcome.get_result()
    extras = getattr(report, "extras", [])

    # Add links in decorators
    links = markers.get_all_markers_links(item, fx_issue_link_pattern, fx_tms_link_pattern)
    markers.add_links(item, extras, links, fx_html, fx_allure, fx_links_column)

    # Whether pytest-html is being used
    executing_pytest_html = fx_html is not None and pytest_html is not None

    # Add extras for skipped or failed setup
    if (
        report.when in ("setup", "teardown") and
        executing_pytest_html and
        (report.failed or report.skipped)
    ):
        if report.failed:
            status = Status.ERROR
        else:  # report.skipped
            status = Status.SKIPPED
        header = decorators.get_header_rows(item, call, report, links, status, fx_exception_verbosity)
        extras.append(pytest_html.extras.html(f'<table class="extras_header">{header}</table>'))

    # If pytest-soft-assert is being used, get the 'soft-assert' fixture and update test result status
    if (
        call.when == "call" and
        "soft_assert" in item.fixturenames and
        item.config.pluginmanager.has_plugin("pytest_soft_assert")
    ):
        pytest_soft_assert = item.config.pluginmanager.get_plugin("pytest_soft_assert")
        report = pytest_soft_assert.update_test_status(report, item, call)

    # Add extras for test execution
    if report.when == "call":
        fixture_requested: bool = True if "report" in item.fixturenames else False
        # Get the 'report' fixture or initialize it if it was not declared in test signature
        if "request" in item.fixturenames:
            feature_request = item.funcargs["request"]
            _fx_report: Extras = feature_request.getfixturevalue("report")
        else:
            # Let's manually instantiate the 'report' fixture
            _fx_report: Extras = Extras("none", 4, None, None)
        fx_report: _Extras = _fx_report._extras

        # Set test status variables
        status = _calculate_status(report)
        failure = status in (Status.FAILED, Status.XFAILED, status.XPASSED, Status.SKIPPED)

        header = decorators.get_header_rows(item, call, report, links, status, fx_exception_verbosity)
        steps = ""

        # Generate HTML code of the test execution steps to be added in the report
        if executing_pytest_html:

            # Verify integrity of 'report' fixture internal lists
            if not utils.check_lists_length(fx_report):
                extras.append(pytest_html.extras.html(f'<table class="extras_header">{header}</table>'))
                report.extras = extras
                return

            # Add steps in the report
            for i in range(len(fx_report.comments)):
                steps += decorators.get_step_row(
                    fx_report.comments[i],
                    fx_report.multimedia[i],
                    fx_report.sources[i],
                    fx_report.attachments[i],
                )

        # Add screenshot for last step
        if fx_screenshots == "last" and failure is False and fixture_requested:
            last_step_added: bool = False
            try:
                last_step_added = fx_report.add_last_screenshot("Last screenshot")
            except Exception:
                last_step_added = True
                fx_report.attach("Error gathering last screenshot", None, None, None)
            if executing_pytest_html and last_step_added:
                steps += decorators.get_step_row(
                    fx_report.comments[-1],
                    fx_report.multimedia[-1],
                    fx_report.sources[-1],
                    fx_report.attachments[-1],
                )

        # Add screenshot for test failure/skip
        if fx_screenshots != "none" and failure and fixture_requested:
            last_step_added: bool = False
            comment_end = ""
            if status == Status.FAILED:
                comment_end = " after failure"
            if status == Status.XFAILED:
                comment_end = " after xfailure"
            if status == Status.SKIPPED:
                comment_end = " after skip"
            try:
                last_step_added = fx_report.add_last_screenshot("Last screenshot" + comment_end)
            except Exception:
                last_step_added = True
                fx_report.attach("Error gathering last screenshot" + comment_end, None, None, None)
            if executing_pytest_html and last_step_added:
                steps += decorators.get_step_row(
                    fx_report.comments[-1],
                    fx_report.multimedia[-1],
                    fx_report.sources[-1],
                    fx_report.attachments[-1],
                    f"extras_color_{status}"
                )

        # Let's put the steps and the header together
        if executing_pytest_html:
            # Add Execution title and horizontal line between the header and the steps table
            if len(steps) > 0:
                header += decorators.get_execution_row()
            extras.append(pytest_html.extras.html(f'<table class="extras_header">{header}</table>'))
            if len(steps) > 0 and header.count("</tr>") > 1:
                extras.append(pytest_html.extras.html('<hr class="extras_separator">'))
            # Append steps table
            if steps != "":
                extras.append(pytest_html.extras.html(f'<table style="width: 100%;">{steps}</table>'))

    report.extras = extras


#
# Pytest-html Hooks
#
if importlib.util.find_spec("html") and is_package_installed("pytest-html"):
    def pytest_html_report_title(report):
        report.title = report.config.getini("extras_title")


#
# Auxiliary function
#
def _calculate_status(report: pytest.TestReport) -> Status:
    """
    Calculate the real status of a test as Status enum.
    This is done to avoid the default pytest behavior of flagging:
        - xfailed tests as skipped
        - xpassed tests as passed.
    """
    status = Status.UNKNOWN
    xfail = hasattr(report, "wasxfail")
    if report.failed:
        status = Status.FAILED
    if report.skipped and not xfail:
        status = Status.SKIPPED
    if report.skipped and xfail:
        status = Status.XFAILED
    if report.passed and xfail:
        status = Status.XPASSED
    if report.passed and not xfail:
        status = Status.PASSED

    return status
