"""Tests for local-only runtime configuration loading."""

from __future__ import annotations

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from urban_renewal_agent.config import load_local_dotenv


class LocalDotenvTests(unittest.TestCase):
    """Keep local configuration convenient without overriding deployment settings."""

    def test_loads_missing_values_but_keeps_existing_environment_values(self) -> None:
        """Use .env as a fallback, allowing an explicit system value to take precedence."""

        with TemporaryDirectory() as directory:
            dotenv_path = Path(directory) / ".env"
            dotenv_path.write_text(
                "MYSQL_USER=file_user\nMYSQL_PASSWORD=file_password\n# comment\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {"MYSQL_USER": "system_user"}, clear=True):
                load_local_dotenv(dotenv_path)

                self.assertEqual(os.environ["MYSQL_USER"], "system_user")
                self.assertEqual(os.environ["MYSQL_PASSWORD"], "file_password")


if __name__ == "__main__":
    unittest.main()
