import os
import pathlib
import pytest
import shutil
import sys
import urllib.request
from typing import Optional


#
# Auxiliary functions used mainly by the pytest-html hoohs.
#

def check_options(htmlpath: Optional[str], allurepath: Optional[str], singlepage: Optional[bool]) -> None:
    """ Verifies if the --html or --alluredir option has been set. """
    if htmlpath is None and allurepath is None:
        message = (
            "\n\nIt appears you are using the pytest-report-extras plugin.\n"
            "This requires either the pytest-html or allure-pytest plugin to generate reports.\n"
            "Please ensure you provide the --html or --alluredir option when running pytest."
        )
        print(message, file=sys.stderr)
    if singlepage:
        message = (
            "\n\nThe pytest-html --self-contained-html option is not supported by pytest-report-extras."
            "This option will be ignored."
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


def create_assets(folder: Optional[str]) -> None:
    """ Recreate HTML report sub-folders and copy/download JS files. """
    if folder is None:
        return
    # Create sub-folders
    try:
        # Create attachments folder
        shutil.rmtree(f"{folder}{os.sep}attachments", ignore_errors=True)
        pathlib.Path(f"{folder}{os.sep}attachments").mkdir(parents=True)
        # Get error image file
        resources_path = pathlib.Path(__file__).parent.parent.joinpath("resources")
        error_img = pathlib.Path(resources_path, "error.png")
        # Create other folders
        for subfolder in ("images", "sources", "videos", "audio"):
            shutil.rmtree(f"{folder}{os.sep}{subfolder}", ignore_errors=True)
            pathlib.Path(f"{folder}{os.sep}{subfolder}").mkdir(parents=True)
        # Copy error.png to images folder
        shutil.copy(str(error_img), f"{folder}{os.sep}images")
    except OSError as error:
        message = ("Cannot create report sub-folders.\n"
                   "pytest-report-extras won't work properly.\n")
        print(message, repr(error), file=sys.stderr)

    # Download or copy JS files
    try:
        pathlib.Path(f"{folder}{os.sep}assets").mkdir(parents=True, exist_ok=True)
        # Download JS files
        urllib.request.urlretrieve(
            "https://cdn.jsdelivr.net/npm/mermaid@latest/dist/mermaid.min.js",
            f"{folder}{os.sep}assets{os.sep}mermaid.min.js"
        )
        urllib.request.urlretrieve(
            "https://cdn.jsdelivr.net/npm/mathjax@latest/tex-mml-chtml.js",
            f"{folder}{os.sep}assets{os.sep}tex-mml-chtml.js"
        )
    except Exception:
        # Copy local JS files if the download fails
        shutil.copy(pathlib.Path(resources_path, "mermaid.min.js"), f"{folder}{os.sep}assets")
        shutil.copy(pathlib.Path(resources_path, "tex-mml-chtml.js"), f"{folder}{os.sep}assets")


def delete_empty_subfolders(folder: Optional[str]) -> None:
    if folder is None:
        return
    try:
        for subfolder in ("sources", "videos", "audio", "attachments"):
            if (
                os.path.exists(f"{folder}{os.sep}{subfolder}") and
                os.path.isdir(f"{folder}{os.sep}{subfolder}") and
                len(os.listdir(f"{folder}{os.sep}{subfolder}")) == 0
            ):
                pathlib.Path(f"{folder}{os.sep}{subfolder}").rmdir()
        # check whether to delete 'images' subfolder
        if os.path.exists(f"{folder}{os.sep}images") and os.path.isdir(f"{folder}{os.sep}images"):
            files = os.listdir(f"{folder}{os.sep}images")
            if len(files) == 1 and files[0] == "error.png":
                shutil.rmtree(f"{folder}{os.sep}images", ignore_errors=True)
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
