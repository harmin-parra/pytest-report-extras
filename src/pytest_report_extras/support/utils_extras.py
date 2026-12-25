import html
import importlib.metadata
import os
import pathlib
import shutil
import sys
import uuid
import xml.etree.ElementTree as ET
from typing import Literal, Optional


#
# Auxiliary functions used by extras related modules
#

error_screenshot = f"images{os.sep}error.png"


def escape_html(text: Optional[str], quote=False) -> Optional[str]:
    """ Escapes HTML characters in a text. """
    if text is None: return ''
    return html.escape(str(text), quote)


def is_package_installed(pkg: str) -> bool:
    """ Whether a python package is installed """
    try:
        importlib.metadata.version(pkg)
        return True
    except importlib.metadata.PackageNotFoundError:
        return False


def get_file_extension(filename: str) -> Optional[str]:
    if not isinstance(filename, str): return None
    ext = pathlib.Path(filename).suffix.lstrip('.')
    return ext if ext != '' else None


#
# Persistence functions
#
def save_data_and_get_uri(
    report_html: str,
    data: str | bytes,
    extension: Optional[str],
    folder: Literal["attachments", "images", "sources", "videos", "audio"]
) -> Optional[str]:
    """
    Saves data (as a string or bytes) in the given HTML report subfolder.
    and returns its relative path to the HTML report subfolder.

    Args:
        report_html: The HTML report folder.
        data: The content in string or bytes to save.
        extension: The extension for the destination file.
        folder: The destination folder.

    Returns:
        The relative path to the HTML report folder of the created file.
    """
    if data in (None, ''):
        return
    if not isinstance(data, (str, bytes)):
        log_error(f"Error saving data of type '{type(data)}'")
        return
    extension = 'attach' if extension in (None, '') else extension
    filename = str(uuid.uuid4()) + '.' + extension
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
        log_error(f"Error saving file into '{folder}' folder:", error)
        raise


def copy_file_and_get_uri(
    report_html: str,
    filepath: str,
    extension: Optional[str],
    folder: Literal["attachments", "images", "sources", "videos", "audio"]
) -> Optional[str]:
    """
    Saves a copy of a file in a given folder
    and returns its relative path to the HTML report folder.

    Args:
        report_html: The HTML report folder.
        filepath: The file to copy.
        extension: The extension for the destination file.
        folder: The destination folder.

    Returns:
        The relative path to the HTML report folder of the saved file.
    """
    if filepath in (None, ''): return None
    if extension is None:
        extension = get_file_extension(filepath)
    extension = 'attach' if extension in (None, '') else extension
    filename = str(uuid.uuid4()) + '.' + extension
    try:
        destination = f"{report_html}{os.sep}{folder}{os.sep}{filename}"
        shutil.copyfile(filepath, destination)
        return f"{folder}{os.sep}{filename}"
    except OSError as error:
        log_error(f"Error copying file '{filepath}' into '{folder}' folder:", error)
        raise


def is_xml(text):
    """ Whether a text is a XML document. """
    try:
        ET.fromstring(text)
        return True
    except ET.ParseError:
        return False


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
    if message is None and error is None: return
    error_repr = None
    if error is not None:
        if len(repr(error)) <= 120 :
            error_repr = repr(error)
        else:
            error_repr = repr(error)[:120] + '....'
    message = f"{message}\n" if error is None else f"{message}\n{error_repr}\n"
    print(message, file=sys.stderr)
