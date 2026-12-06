import os
import pathlib
import pytest
import shutil
import sys
from typing import Optional


#
# Auxiliary functions used mainly by the pytest-html hoohs.
#

def check_options(htmlpath: Optional[str], allurepath: Optional[str], singlepage: Optional[bool]) -> None:
    """ Verifies if the --html or --alluredir option has been set. """
    if htmlpath is None and allurepath is None:
        message = (
            "\nIt appears you are using the pytest-report-extras plugin.\n"
            "This requires either the pytest-html or allure-pytest plugin to generate reports.\n"
            "Please ensure you provide the --html or --alluredir option when running pytest.\n"
        )
        print(message, file=sys.stderr)
    if singlepage:
        message = (
            "\nThe pytest-html --self-contained-html option is not supported by pytest-report-extras.\n"
            "This option will be ignored.\n"
        )
        print(message, file=sys.stderr)


def check_lists_length(fx_extras) -> bool:
    """
    Verifies if the comment, multimedia, page source and attachment lists have the same length

    Args:
        fx_extras (Extras): The report extras.
    """
    message = (
               "The 'report' fixture is in an invalid state.\n"
               "'multimedia', 'comments', 'sources', and 'attachments' lists don't have the same length.\n"
               "Steps won't be logged for this test in pytest-html report.\n"
    )
    if not (fx_extras.check_internal_state()):
        print(message, file=sys.stderr)
        return False
    else:
        return True


def create_assets(htmlpath: Optional[str]) -> None:
    """ Recreate report sub-folders. """
    if htmlpath is None:
        return
    folder = f"{htmlpath}{os.sep}"
    try:
        # Create downloads folder
        shutil.rmtree(f"{folder}downloads", ignore_errors=True)
        pathlib.Path(f"{folder}downloads").mkdir(parents=True)
        # Get error image file
        resources_path = pathlib.Path(__file__).parent.parent.joinpath("resources")
        error_img = pathlib.Path(resources_path, "error.png")
        # Create other folders
        for subfolder in ("images", "sources", "videos", "audio"):
            shutil.rmtree(f"{folder}{subfolder}", ignore_errors=True)
            pathlib.Path(f"{folder}{subfolder}").mkdir(parents=True)
        # Copy error.png to images folder
        shutil.copy(str(error_img), f"{folder}images")
    except OSError as error:
        message = ("Cannot create report sub-folders.\n"
                   "pytest-report-extras won't work properly.\n")
        print(message, repr(error), file=sys.stderr)


def delete_empty_subfolders(htmlpath: Optional[str]) -> None:
    if htmlpath is None:
        return
    folder = f"{htmlpath}{os.sep}"
    try:
        for subfolder in ("sources", "videos", "audio", "downloads"):
            if (
                os.path.exists(f"{folder}{subfolder}") and
                os.path.isdir(f"{folder}{subfolder}") and
                len(os.listdir(f"{folder}{subfolder}")) == 0
            ):
                pathlib.Path(f"{folder}{subfolder}").rmdir()
        # check whether to delete 'images' subfolder
        if os.path.exists(f"{folder}images") and os.path.isdir(f"{folder}images"):
            files = os.listdir(f"{folder}images")
            if len(files) == 1 and files[0] == "error.png":
                shutil.rmtree(f"{folder}images", ignore_errors=True)
    except OSError:
        pass


def get_folder(filepath: Optional[str]) -> Optional[str]:
    """
    Returns the folder of a filepath.

    Args:
        filepath: The filepath.
    """
    folder = None
    if filepath is not None:
        folder = os.path.dirname(filepath)
    return folder if folder != '' else '.'


def get_scenario_steps(item: pytest.Item) -> str:
    """ Return the steps of a pytest-bdd test scenario """
    result = ""
    try:
        for step in item.__scenario_report__.scenario.steps:
            result += f"{step.keyword} {step.name}\n"
    except Exception:
        pass
    return result
