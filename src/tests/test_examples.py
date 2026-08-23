"""Tests for the executable public API examples.

Author: Richard Foltyn
"""

from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.parametrize(
    'script',
    ['content.py', 'structured_table.py', 'dataframes.py'],
)
def test_example_runs(script: str) -> None:
    """
    Run an example as a standalone script.

    Parameters
    ----------
    script
        Example filename under the repository's ``examples`` directory.
    """
    root = Path(__file__).parents[2]
    subprocess.run(
        [sys.executable, str(root / 'examples' / script)],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
