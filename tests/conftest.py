"""Keep one QApplication alive throughout the test session."""
import gc
import os
import sys

import pytest

_application = None


@pytest.fixture(scope="session")
def qt_application():
    global _application
    if sys.platform != "win32":
        pytest.skip("Windows Qt tests")
    previous = os.environ.get("QT_QPA_PLATFORM")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    app = _application = QApplication.instance() or QApplication([])
    yield app
    from PySide6.QtCore import QCoreApplication, QEvent
    for widget in app.topLevelWidgets():
        widget.close()
        widget.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()
    gc.collect()
    if previous is None:
        os.environ.pop("QT_QPA_PLATFORM", None)
