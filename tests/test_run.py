"""
This module contains example tests for a Kedro project.
Tests should be placed in ``src/tests``, in modules that mirror your
project's structure, and in files named test_*.py.
"""
import pytest
from pathlib import Path
import os
import shutil

from kedro.framework.session import KedroSession
from kedro.framework.startup import bootstrap_project

# The tests below are here for the demonstration purpose
# and should be replaced with the ones testing the project
# functionality

try:
    import pyspark  # noqa: F401
except ImportError:
    pyspark = None


def _java_available() -> bool:
    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        return True
    return shutil.which("java") is not None


class TestKedroRun:
    @pytest.mark.skipif(
        pyspark is None or not _java_available(),
        reason=(
            "Full Kedro run requires pyspark and a Java runtime (JAVA_HOME or java in PATH)."
        ),
    )
    def test_kedro_run(self):
        bootstrap_project(Path.cwd())

        with KedroSession.create(project_path=Path.cwd()) as session:
            assert session.run() is not None
