import html
import importlib.metadata
import os
import pathlib
import shutil
import sys
import uuid
from typing import Literal, Optional


#
# Auxiliary functions used by extras related modules
#

error_screenshot = f"images{os.sep}error.png"


def escape_html(text: Optional[str], quote=False) -> Optional[str]:
    """ Escapes HTML characters in a text. """
    if text is None:
        return ''
    return html.escape(str(text), quote)


def is_package_installed(pkg: str) -> bool:
    """ Whether a python package is installed """
    try:
        importlib.metadata.version(pkg)
        return True
    except importlib.metadata.PackageNotFoundError:
        return False


#
# Persistence functions
#
def save_data_and_get_uri(
    report_html: str,
    data: str | bytes,
    extension: Optional[str],
    folder: Literal["downloads", "images", "sources", "videos", "audio"]
) -> Optional[str]:
    """
    Saves data (as a string or bytes) in a file in the 'downloads' folder
    and returns its relative path to the HTML report folder.

    Args:
        report_html: The HTML report folder.
        data: The content in string or bytes to save.
        extension: The extension for the destination file.
        folder: The destination folder.

    Returns:
        The relative path to the HTML report folder of the created file.
    """
    if data in (None, ''):
        return None
    extension = '' if extension is None else '.' + extension
    filename = str(uuid.uuid4()) + extension
    try:
        destination = f"{report_html}{os.sep}{folder}{os.sep}{filename}"
        if isinstance(data, bytes):
            f = open(destination, 'wb')
        else:
            f = open(destination, 'wt')
        f.write(data)
        f.close()
        return f"{folder}{os.sep}{filename}"
    except OSError as error:
        log_error(None, f"Error saving file into '{folder}' folder:", error)
        raise


def copy_file_and_get_uri(
    report_html: str,
    filepath: str,
    extension: Optional[str],
    folder: Literal["downloads", "images", "sources", "videos", "audio"]
) -> Optional[str]:
    """
    Saves a copy of a file in a given folder
    and returns its relative path to the HTML report folder.

    Args:
        report_html: The HTML report folder.
        filepath: The name of the file to copy.
        extension: The extension for the destination file.
        folder: The destination folder.

    Returns:
        The relative path to the HTML report folder of the saved file.
    """
    if filepath in (None, ''):
        return None
    # Skip copy if file already present in destination folder
    if pathlib.Path(filepath).parent == pathlib.Path(pathlib.Path.cwd(), report_html, folder):
        return f"{folder}{os.sep}{pathlib.Path(filepath).name}"
    if extension is None and filepath.rfind('.') != -1:
        extension = filepath[filepath.rfind('.') + 1:]
    extension = '' if extension is None else '.' + extension
    filename = str(uuid.uuid4()) + extension
    try:
        destination = f"{report_html}{os.sep}{folder}{os.sep}{filename}"
        shutil.copyfile(filepath, destination)
        return f"{folder}{os.sep}{filename}"
    except OSError as error:
        log_error(None, f"Error copying file '{filepath}' into '{folder}' folder:", error)
        raise


#
# Logger function
#
def log_error(
    message: Optional[str],
    error: Optional[Exception] = None
) -> None:
    """
    Appends an error message in the stderr section of a test report.

    Args:
        message: The message to log.
        error: The exception to log (optional).
    """
    if message is None and error is None:
        return
    message = f"{message}\n" if error is None else f"{message}\n{repr(error)}\n"
    print(message, file=sys.stderr)
