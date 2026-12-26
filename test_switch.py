"""只用临时文件和示例邮箱，不碰真实登录和桌面进程。"""
import base64
from datetime import datetime, timezone
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

loader = importlib.machinery.SourceFileLoader("switcher", str(Path(__file__).with_name("chatgpt-switch")))
spec = importlib.util.spec_from_loader(loader.name, loader)
s = importlib.util.module_from_spec(spec)
loader.exec_module(s)

NOW = 1800000000
DAY = 86400


def fixture(email, remaining=10 * DAY, age=0):
    payload = base64.urlsafe_b64encode(json.dumps({"exp": NOW + remaining}).encode()).decode().rstrip("=")
    return json.dumps({"email": email, "tokens": {"access_token": f"test.{payload}.test"},
                       "last_refresh": datetime.fromtimestamp(NOW - age, timezone.utc).isoformat()})


class SwitchTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.store = self.home / ".chatgpt-switch"
        self.store.mkdir(mode=0o700)
        self.active = self.home / "auth.json"
        self.other = self.store / "other.json"
        self.first = "first@example.com"
        self.second = "second@example.com"
        self.active.write_text(fixture(self.first))
        self.active.chmod(0o600)
        self.running = True
        self.notify = Mock()
        self.stop = Mock()
        self.refresh = Mock()
        self.mock = patch.multiple(s, HOME=self.home, account=self.account, running=lambda: False,
                                   stop_app=self.stop, start_app=lambda: None, daemon=self.daemon,
                                   notify_failure=self.notify)
        self.mock.start()
        self.addCleanup(self.mock.stop)
        clock = patch.object(s.time, "time", return_value=NOW)
        clock.start()
        self.addCleanup(clock.stop)

    def daemon(self, action):
        if action == "version":
            return "running" if self.running else "stopped"
        self.running = action == "start"

    def account(self, home, login=False, refresh=False):
        path = home / "auth.json"
        if login:
            path.write_text(fixture(self.second))
            path.chmod(0o600)
        email = json.loads(path.read_text())["email"]
        if refresh:
            self.assertNotEqual(home, self.home)
            self.refresh(email)
            path.write_text(fixture(email))
        return email

    def setup_account(self, email="second@example.com"):
        with patch("builtins.input", return_value=email):
            s.setup(self.store, self.first)

    def renew(self):
        with patch("sys.argv", ["chatgpt-switch", "renew"]):
            s.main()

    def test_roundtrip(self):
        self.setup_account()
        original = self.active.stat().st_ino
        s.switch(self.store, self.first, self.second)
        self.assertEqual(self.other.stat().st_ino, original)
        self.assertEqual(self.account(self.home), self.second)
        s.switch(self.store, self.second, self.first)
        self.assertEqual(self.active.stat().st_ino, original)
        self.assertTrue(self.running)
        self.refresh.assert_not_called()

    def test_wrong_login(self):
        with self.assertRaisesRegex(RuntimeError, "实际授权邮箱为 second@example.com，目标为 wrong@example.com"):
            self.setup_account("wrong@example.com")
        self.assertEqual(self.account(self.home), self.first)
        self.assertEqual(list(self.store.iterdir()), [])

    def test_preserve_configured_order_when_active_is_second(self):
        mapping = self.store / "accounts.json"
        mapping.write_text(json.dumps([self.second, self.first]))
        self.setup_account()
        self.assertEqual(json.loads(mapping.read_text()), [self.second, self.first])
        self.assertEqual(self.other.read_text(), fixture(self.second))
        self.assertEqual(self.active.read_text(), fixture(self.first))

    def test_no_file_after_callback(self):
        with patch.object(s, "account", return_value=None), self.assertRaisesRegex(RuntimeError, "未写入"):
            self.setup_account()
        self.assertFalse(self.other.exists())

    def test_missing_identity_after_callback(self):
        def login_only(home, login=False):
            if login:
                self.account(home, login=True)
        with patch.object(s, "account", side_effect=login_only), self.assertRaisesRegex(RuntimeError, "未读到"):
            self.setup_account()
        self.assertFalse(self.other.exists())

    def test_wrong_reauthorization_keeps_existing_backup(self):
        self.setup_account()
        old = self.other.read_bytes()
        self.second = self.first
        with self.assertRaisesRegex(RuntimeError, "实际授权邮箱"):
            self.setup_account()
        self.assertEqual(self.other.read_bytes(), old)

    def test_cancel_login(self):
        self.setup_account("")
        self.assertFalse(self.other.exists())

    def test_bad_slot_before_quit(self):
        self.setup_account()
        self.other.write_text(fixture("wrong@example.com"))
        with self.assertRaises(RuntimeError):
            s.switch(self.store, self.first, self.second)
        self.assertEqual(self.account(self.home), self.first)
        self.stop.assert_not_called()
        self.notify.assert_called_once()

    def test_bad_slot_rolls_back(self):
        self.setup_account()
        self.stop.side_effect = lambda: self.other.write_text(fixture("wrong@example.com"))
        with self.assertRaises(RuntimeError):
            s.switch(self.store, self.first, self.second)
        self.assertEqual(self.account(self.home), self.first)
        self.assertEqual(self.other.read_text(), fixture("wrong@example.com"))
        self.assertTrue(self.running)

    def test_stop_failure(self):
        self.setup_account()
        self.stop.side_effect = RuntimeError
        with self.assertRaises(RuntimeError):
            s.switch(self.store, self.first, self.second)
        self.assertEqual(self.account(self.home), self.first)

    def test_permissions(self):
        self.setup_account()
        self.other.chmod(0o644)
        with self.assertRaises(RuntimeError):
            s.switch(self.store, self.first, self.second)
        self.assertEqual(self.account(self.home), self.first)

    def test_skip_no_backup(self):
        self.renew()
        self.refresh.assert_not_called()

    def test_thresholds_and_no_repeat(self):
        self.setup_account()
        for remaining, age, due in [(2*DAY+1, 5*DAY-1, False), (2*DAY, DAY, True),
                                     (5*DAY, 5*DAY, True), (-DAY, 8*DAY, True)]:
            with self.subTest(remaining=remaining, age=age):
                self.refresh.reset_mock()
                self.other.write_text(fixture(self.second, remaining, age))
                self.renew()
                self.renew()
                self.assertEqual(self.refresh.call_count, int(due))
                self.assertEqual(self.active.read_text(), fixture(self.first))
                if due:
                    self.assertEqual(self.other.read_text(), fixture(self.second))
        self.stop.assert_not_called()

    def test_refresh_before_switch(self):
        self.setup_account()
        self.other.write_text(fixture(self.second, age=6*DAY))
        self.stop.side_effect = lambda: self.refresh.assert_called_once_with(self.second)
        s.switch(self.store, self.first, self.second)
        self.assertEqual(self.active.read_text(), fixture(self.second))
        self.other.write_text(fixture(self.first, age=7*DAY))
        self.renew()
        self.refresh.assert_called_with(self.first)

    def test_failure_no_exchange(self):
        self.setup_account()
        original = fixture(self.second, age=6*DAY)
        self.other.write_text(original)
        self.refresh.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            s.switch(self.store, self.first, self.second)
        self.assertEqual(self.other.read_text(), original)
        self.assertEqual(self.account(self.home), self.first)
        self.notify.assert_called_once()
        self.stop.assert_not_called()

    def test_unchanged_timestamp_is_not_success(self):
        self.setup_account()
        original = fixture(self.second, age=6*DAY)
        self.other.write_text(original)
        with patch.object(s, "account", return_value=self.second):
            with self.assertRaisesRegex(RuntimeError, "未确认"):
                s.check_backup(self.store, self.second)
        self.assertEqual(self.other.read_text(), original)

    def test_cli_already_refreshed_on_read(self):
        self.setup_account()
        self.other.write_text(fixture(self.second, age=9*DAY))
        def refresh_on_read(home):
            (home / "auth.json").write_text(fixture(self.second))
            return self.second
        with patch.object(s, "account", side_effect=refresh_on_read) as read:
            s.check_backup(self.store, self.second)
        read.assert_called_once()
        self.assertEqual(self.other.read_text(), fixture(self.second))

    def test_busy(self):
        self.setup_account()
        self.other.write_text(fixture(self.second, age=6*DAY))
        with (self.store / "switch.lock").open("a") as lock:
            s.fcntl.flock(lock, s.fcntl.LOCK_EX)
            self.renew()
        self.refresh.assert_not_called()


if __name__ == "__main__":
    unittest.main()
