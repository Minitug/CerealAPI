from unittest.mock import Mock

import pytest

from PySide6.QtCore import QThread, QThreadPool

from frontend.Workers.worker import Worker


@pytest.fixture
def thread_pool():
    pool = QThreadPool()

    yield pool

    pool.waitForDone()


def test_worker_result(qtbot):
    worker = Worker(lambda: 42)

    with qtbot.waitSignal(
        worker.signals.result,
        timeout=1000
    ) as signal:
        worker.run()

    assert signal.args == [42]


def test_worker_arguments(qtbot):
    function = Mock(return_value="Success")

    worker = Worker(
        function,
        10,
        20,
        name="Test"
    )

    with qtbot.waitSignal(
        worker.signals.result,
        timeout=1000
    ) as signal:
        worker.run()

    function.assert_called_once_with(10, 20, name="Test")
    assert signal.args == ["Success"]


def test_worker_none_result(qtbot):
    worker = Worker(lambda: None)

    with qtbot.waitSignal(
        worker.signals.result,
        timeout=1000
    ) as signal:
        worker.run()

    assert signal.args == [None]


def test_worker_error(qtbot):
    error = ValueError("Invalid input")
    function = Mock(side_effect=error)
    worker = Worker(function)

    with qtbot.waitSignal(
        worker.signals.error,
        timeout=1000
    ) as signal:
        worker.run()

    assert signal.args[0] is error


def test_no_error_on_success(qtbot):
    worker = Worker(lambda: 42)

    with qtbot.assertNotEmitted(worker.signals.error):
        worker.run()


def test_no_result_on_error(qtbot):
    function = Mock(side_effect=RuntimeError("Failed"))
    worker = Worker(function)

    with qtbot.assertNotEmitted(worker.signals.result):
        worker.run()


@pytest.mark.parametrize("fails", [False, True])
def test_worker_finished(qtbot, fails):
    function = Mock(return_value=42)

    if fails:
        function.side_effect = RuntimeError("Failed")

    worker = Worker(function)

    with qtbot.waitSignal(
        worker.signals.finished,
        timeout=1000
    ):
        worker.run()


def test_success_signal_order(qtbot):
    worker = Worker(lambda: 42)

    with qtbot.waitSignals(
        [
            worker.signals.result,
            worker.signals.finished
        ],
        timeout=1000,
        order="strict"
    ):
        worker.run()


def test_error_signal_order(qtbot):
    function = Mock(side_effect=RuntimeError("Failed"))
    worker = Worker(function)

    with qtbot.waitSignals(
        [
            worker.signals.error,
            worker.signals.finished
        ],
        timeout=1000,
        order="strict"
    ):
        worker.run()


def test_background_execution(qtbot, thread_pool):
    gui_thread = QThread.currentThread()

    def get_current_thread():
        return QThread.currentThread()

    worker = Worker(get_current_thread)

    with qtbot.waitSignal(
        worker.signals.result,
        timeout=5000
    ) as signal:
        thread_pool.start(worker)

    assert signal.args[0] != gui_thread


def test_background_error(qtbot, thread_pool):
    error = RuntimeError("Background failure")
    function = Mock(side_effect=error)
    worker = Worker(function)

    with qtbot.waitSignal(
        worker.signals.error,
        timeout=5000
    ) as signal:
        thread_pool.start(worker)

    assert signal.args[0] is error
