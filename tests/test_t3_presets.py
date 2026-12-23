"""用临时文件及合成令牌覆盖预设切换，不访问真实提供方。"""

import json
import sqlite3
import tempfile
import tomllib
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from server.rules import Problem
from server.t3_presets import Presets, render


class ProviderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.t3 = SimpleNamespace(
            home=Path(tmp.name).resolve() / ".t3", reload_provider=Mock()
        )
        self.store = Presets(self.t3)
        self.store.config.parent.mkdir()
        self.t3.home.mkdir()
        (self.t3.home / "userdata").mkdir()
        self.db = sqlite3.connect(self.t3.home / "userdata/statev2.sqlite")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE orchestration_v2_projection_runs(completed_at);
            CREATE TABLE orchestration_v2_projection_runtime_requests(resolved_at,status);
        """)
        self.row = dict(
            name="本机",
            model="lab-a",
            key="TEST-ONE",
            url="http://127.0.0.1:8080",
            headers={"extra": "TEST-HEADER"},
        )
        self.old = render("[features]\nenable_mcp_apps = true\n", self.row)
        self.store.config.write_bytes(self.old)
        self.second = dict(
            name="备用", model="lab-b", key="TEST-TWO", url="https://sample.invalid/v1"
        )

    def change(self, action, **values):
        view = self.store.manage(
            dict(action=action, revision=self.store.view()["revision"], **values)
        )
        self.assertNotIn("TEST-", json.dumps(view))
        return view

    def test_round_trip(self):
        first = self.store.view()["active"]
        after = self.change("save", **self.second)
        self.assertEqual(first, after["active"])
        self.t3.reload_provider.assert_not_called()
        self.assertEqual(self.store.config.read_bytes(), self.old)
        self.store = Presets(self.t3)
        other = next(r["id"] for r in after["items"] if r["name"] == self.second["name"])
        self.assertEqual(self.change("use", id=other)["active"], other)
        cfg = tomllib.loads(self.store.config.read_text())
        self.assertTrue(cfg["features"]["enable_mcp_apps"])
        self.assertNotIn("http_headers", cfg["model_providers"]["custom"])
        self.assertEqual(
            cfg["model_providers"]["custom"]["experimental_bearer_token"], "TEST-TWO"
        )
        self.change("use", id=first)
        self.assertEqual(self.store.config.read_bytes(), self.old)
        self.change("delete", id=other)
        with self.assertRaises(Problem):
            self.change("delete", id=first)
        for path in (self.store.config, self.store.catalog):
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_busy_and_failed_reload(self):
        self.db.execute("INSERT INTO orchestration_v2_projection_runs VALUES (NULL)")
        self.db.commit()
        with self.assertRaisesRegex(Problem, "回合"):
            self.change("save", activate=True, **self.second)
        self.t3.reload_provider.assert_not_called()
        self.db.execute("DELETE FROM orchestration_v2_projection_runs")
        self.db.commit()
        self.t3.reload_provider.side_effect = [OSError(), None]
        with self.assertRaisesRegex(Problem, "恢复"):
            self.change("save", activate=True, **self.second)
        self.assertEqual(self.store.config.read_bytes(), self.old)
        self.assertFalse(self.store.catalog.exists())

    def test_credential_boundaries(self):
        first = self.store.view()["active"]
        for url in (
            "http://external.example",
            "https://user:password@sample.invalid",
            "https://sample.invalid/?key=secret",
            "https://sample.invalid/v1/responses",
        ):
            with self.assertRaises(Problem):
                self.change("save", **{**self.second, "url": url})
        with self.assertRaises(Problem):
            self.change("save", id=first, **{**self.second, "key": ""})
        self.change(
            "save", id=first, **{**self.second, "url": self.row["url"], "key": ""}
        )
        saved = tomllib.loads(self.store.config.read_text())["model_providers"][
            "custom"
        ]
        self.assertEqual(saved["experimental_bearer_token"], self.row["key"])
        self.assertEqual(saved["http_headers"], self.row["headers"])
        self.change("save", id=first, **self.second)
        self.assertNotIn(
            "http_headers",
            tomllib.loads(self.store.config.read_text())["model_providers"]["custom"],
        )

    def test_stale_view(self):
        rev = self.store.view()["revision"]
        self.change("save", **self.second)
        with self.assertRaisesRegex(Problem, "变动"):
            self.store.manage(dict(action="use", id="imported", revision=rev))
