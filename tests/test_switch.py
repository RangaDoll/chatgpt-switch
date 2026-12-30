"""Use temporary files and example emails without touching real accounts or desktop processes."""
import base64
from datetime import datetime, timezone
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

loader = importlib.machinery.SourceFileLoader("switcher", str(Path(__file__).resolve().parents[1] / "scripts/chatgpt-switch"))
spec = importlib.util.spec_from_loader(loader.name, loader)
s = importlib.util.module_from_spec(spec)
loader.exec_module(s)

NOW = 1800000000
DAY = 86400


def fixture(email, remaining=10 * DAY, age=0):
    payload = base64.urlsafe_b64encode(json.dumps({"exp": NOW + remaining}).encode()).decode().rstrip("=")
    identity = base64.urlsafe_b64encode(json.dumps({"email": email}).encode()).decode().rstrip("=")
    return json.dumps({"email": email, "auth_mode": "chatgpt",
                       "tokens": {"access_token": f"test.{payload}.test", "id_token": f"test.{identity}.test"},
                       "last_refresh": datetime.fromtimestamp(NOW - age, timezone.utc).isoformat()})


class SwitchTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.store = self.home / ".chatgpt-switch"
        self.store.mkdir(mode=0o700)
        self.active = self.home / "auth.json"
        self.mapping = self.store / "accounts.json"
        self.other = self.store / "account-2.json"
        self.first = "first@example.com"
        self.second = "second@example.com"
        self.login_email = self.second
        self.active.write_text(fixture(self.first))
        self.active.chmod(0o600)
        self.running = True
        self.notify = Mock()
        self.stop = Mock()
        self.refresh = Mock()
        self.library = self.home / "Library"
        self.agents = self.library / "LaunchAgents"
        self.agent = self.agents / "local.chatgpt-switch-renew.plist"
        launch = patch.object(s.subprocess, "run", return_value=Mock(returncode=0))
        self.launch = launch.start()
        self.addCleanup(launch.stop)
        self.mock = patch.multiple(s, HOME=self.home, LIBRARY=self.library,
                                   account=self.account, running=lambda: False,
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
            path.write_text(fixture(self.login_email))
            path.chmod(0o600)
        email = json.loads(path.read_text())["email"]
        if refresh:
            self.assertNotEqual(home, self.home)
            self.refresh(email)
            path.write_text(fixture(email))
        return email

    def setup_account(self, email="second@example.com"):
        with patch("builtins.input", return_value=email):
            accounts = json.loads(self.mapping.read_text()) if self.mapping.exists() else []
            s.setup(self.store, self.first, accounts)

    def command(self, *args):
        with patch("sys.argv", ["chatgpt-switch", *args]), patch.dict(s.os.environ, {}, clear=True):
            s.main()

    def renew(self):
        self.command("renew")

    def add(self, email):
        self.login_email = email
        with patch("builtins.input", return_value=email.upper()):
            self.command("setup")

    def test_setup_registers_once(self):
        domain = f"gui/{s.os.getuid()}"
        self.launch.side_effect = [Mock(returncode=113), Mock(returncode=0), Mock(returncode=0)]
        self.add(self.second)
        job = s.plistlib.loads(self.agent.read_bytes())
        self.assertEqual(job["ProgramArguments"],
                         [str(Path(s.__file__).resolve()), "renew"])
        self.assertTrue(job["RunAtLoad"])
        self.assertEqual(job["StartCalendarInterval"],
                         [{"Hour": 9, "Minute": 0}, {"Hour": 21, "Minute": 0}])
        self.assertTrue(Path(job["StandardErrorPath"]).parent.is_dir())
        self.launch.assert_called_with(["/bin/launchctl", "bootstrap", domain, str(self.agent)], check=True)
        self.add("third@example.com")
        self.launch.assert_called_with(["/bin/launchctl", "print", f'{domain}/{job["Label"]}'],
                                       capture_output=True)
        self.assertEqual(self.launch.call_count, 3)
        self.assertEqual(list(self.agents.iterdir()), [self.agent])

    def test_setup_preserves_legacy_agent(self):
        self.agents.mkdir(parents=True)
        label = "user.chatgpt-switch-renew"
        path = self.agents / f"{label}.plist"
        original = s.plistlib.dumps({"Label": label, "StartCalendarInterval": {"Hour": 8},
                                   "ProgramArguments": ["/usr/bin/python3", "-B", s.__file__, "renew"]})
        path.write_bytes(original)
        self.add(self.second)
        self.launch.assert_called_once_with(["/bin/launchctl", "print", f"gui/{s.os.getuid()}/{label}"],
                                            capture_output=True)
        self.assertEqual(path.read_bytes(), original)
        self.assertFalse(self.agent.exists())

    def test_registration_failure_can_retry_without_login(self):
        self.launch.side_effect = [Mock(returncode=113), s.subprocess.CalledProcessError(5, "bootstrap"),
                                   Mock(returncode=113), Mock(returncode=0)]
        with self.assertRaisesRegex(RuntimeError, "Account saved.*enable-renew"):
            self.add(self.second)
        self.assertEqual(self.other.read_text(), fixture(self.second))
        with patch.object(s, "account", side_effect=AssertionError):
            self.command("enable-renew")
        self.assertEqual(self.launch.call_count, 4)
        self.assertEqual(self.launch.call_args[0][0][1], "bootstrap")

    def test_no_registration_without_authorization(self):
        with patch("builtins.input", return_value=""):
            self.command("setup")
        with patch("builtins.input", return_value="wrong@example.com"), self.assertRaises(RuntimeError):
            self.command("setup")
        with self.assertRaises(RuntimeError):
            self.command("enable-renew")
        self.launch.assert_not_called()
        self.assertFalse(self.agents.exists())

    def test_opt_out_at_first_setup(self):
        with patch("builtins.input", return_value=self.second):
            self.command("setup", "--no-renew")
        self.add("third@example.com")
        self.assertFalse(self.agent.exists())
        self.launch.assert_not_called()
        with patch("builtins.print") as output:
            self.command("status")
        output.assert_any_call("Scheduled refresh is disabled.")
        self.launch.side_effect = [Mock(returncode=113), Mock(returncode=0)]
        self.command("enable-renew")
        self.assertTrue(self.agent.is_file())
        self.assertFalse((self.store / "renew-disabled").exists())

    def test_no_renew_leaves_active_job_alone(self):
        self.add(self.second)
        original = self.agent.read_bytes()
        self.launch.reset_mock()
        self.login_email = "third@example.com"
        with patch("builtins.input", return_value=self.login_email):
            self.command("setup", "--no-renew")
        self.launch.assert_not_called()
        self.assertEqual(self.agent.read_bytes(), original)
        self.assertFalse((self.store / "renew-disabled").exists())

    def test_cancel_and_invalid_flag_keep_default(self):
        with patch("builtins.input", return_value=""):
            self.command("setup", "--no-renew")
        with patch("sys.stderr"), self.assertRaises(SystemExit):
            self.command("renew", "--no-renew")
        self.add(self.second)
        self.assertTrue(self.agent.is_file())

    def test_disable_persists_and_enable_restores_schedule(self):
        self.add(self.second)
        job = s.plistlib.loads(self.agent.read_bytes())
        job["StartCalendarInterval"] = {"Hour": 8, "Minute": 30}
        self.agent.write_bytes(s.plistlib.dumps(job))
        self.command("disable-renew")
        self.launch.assert_called_with(["/bin/launchctl", "bootout",
                                        f"gui/{s.os.getuid()}/{self.agent.stem}"], check=True)
        self.launch.reset_mock()
        self.command("disable-renew")
        self.add("third@example.com")
        self.add(self.second)
        self.assertFalse(self.agent.exists())
        self.launch.assert_not_called()
        self.launch.side_effect = [Mock(returncode=113), Mock(returncode=0), Mock(returncode=0)]
        self.command("enable-renew")
        self.assertEqual(s.plistlib.loads(self.agent.read_bytes()), job)
        with patch("builtins.print") as output:
            self.command("status")
        output.assert_any_call("Scheduled refresh is enabled.")

    def test_disabled_manual_and_before_switch_renew(self):
        self.add(self.second)
        self.command("disable-renew")
        self.other.write_text(fixture(self.second, age=6*DAY))
        self.renew()
        self.refresh.assert_called_once_with(self.second)
        self.refresh.reset_mock()
        self.other.write_text(fixture(self.second, age=6*DAY))
        self.command("2")
        self.refresh.assert_called_once_with(self.second)
        self.assertFalse(self.agent.exists())

    def test_failed_reenable_preserves_opt_out(self):
        self.add(self.second)
        self.command("disable-renew")
        self.launch.side_effect = [Mock(returncode=113), s.subprocess.CalledProcessError(5, "bootstrap")]
        with self.assertRaises(s.subprocess.CalledProcessError):
            self.command("enable-renew")
        self.add("third@example.com")
        self.assertFalse(self.agent.exists())
        self.assertTrue((self.store / "renew-disabled" / self.agent.name).exists())

    def test_failed_bootout_preserves_schedule(self):
        self.add(self.second)
        self.launch.side_effect = [Mock(returncode=0), s.subprocess.CalledProcessError(5, "bootout")]
        with self.assertRaises(s.subprocess.CalledProcessError):
            self.command("disable-renew")
        self.assertTrue(self.agent.is_file())
        self.assertFalse((self.store / "renew-disabled").exists())

    def test_status_unloaded_agent(self):
        self.add(self.second)
        self.launch.return_value = Mock(returncode=113)
        with patch("builtins.print") as output:
            self.command("status")
        output.assert_any_call("Scheduled refresh is not loaded. Run chatgpt-switch enable-renew.")

    def test_background_handoff_from_codex(self):
        self.add(self.second)
        jobs = []

        def submit(command, check):
            self.assertTrue(check)
            self.assertEqual(command[:3], ["/bin/launchctl", "bootstrap", f"gui/{s.os.getuid()}"])
            with (self.store / "switch.lock").open("a") as lock:
                s.fcntl.flock(lock, s.fcntl.LOCK_EX | s.fcntl.LOCK_NB)
            jobs.append(s.plistlib.loads(Path(command[3]).read_bytes()))

        with patch.dict(s.os.environ, {"CODEX_THREAD_ID": "test"}), patch.object(
                s.subprocess, "run", side_effect=submit):
            with patch("sys.argv", ["chatgpt-switch", "2"]), self.assertRaises(RuntimeError):
                s.main()
            with patch("sys.argv", ["chatgpt-switch", "--background", "1"]):
                s.main()
            with patch("sys.argv", ["chatgpt-switch", "--background", "2"]):
                s.main()
        self.assertEqual(len(jobs), 1)
        self.assertNotIn("sleep", jobs[0]["ProgramArguments"][2])
        self.assertTrue(jobs[0]["RunAtLoad"])
        self.assertNotIn("KeepAlive", jobs[0])
        self.assertEqual(jobs[0]["ProgramArguments"][-4:],
                         ["/usr/bin/python3", "-B", str(Path(s.__file__).resolve()), "2"])
        self.stop.assert_not_called()
        self.assertEqual(self.account(self.home), self.first)

    def test_optional_delay(self):
        self.add(self.second)
        with patch.object(s, "schedule_switch") as schedule:
            with patch("sys.argv", ["chatgpt-switch", "2", "--delay", "30"]):
                s.main()
            schedule.assert_called_once_with(self.store, 2, 30)
            with patch("sys.argv", ["chatgpt-switch", "2", "--delay", "-1"]), patch(
                    "sys.stderr"), self.assertRaises(SystemExit):
                s.main()
            schedule.assert_called_once()
        self.stop.assert_not_called()

    def test_background_launch_failure_keeps_session(self):
        self.add(self.second)
        with patch("sys.argv", ["chatgpt-switch", "--background", "2"]), patch.object(
                s.subprocess, "run", side_effect=s.subprocess.CalledProcessError(5, "launchctl")):
            with self.assertRaises(s.subprocess.CalledProcessError):
                s.main()
        self.stop.assert_not_called()
        self.assertEqual(self.account(self.home), self.first)
        self.assertEqual(self.other.read_text(), fixture(self.second))

    def test_many_accounts(self):
        emails = [self.first, self.second] + [f"user{i}@example.com" for i in range(3, 13)]
        self.add(self.second)
        self.command("2")
        for email in emails[2:]:
            self.add(email)
        self.assertEqual(json.loads(self.mapping.read_text()), emails)
        for number in [12, 1, 7, 2, 3, 3, 1]:
            self.command(str(number))
            self.assertEqual(self.account(self.home), emails[number-1])
            for idx, email in enumerate(emails, 1):
                path = self.store / f"account-{idx}.json"
                if idx == number:
                    self.assertFalse(path.exists())
                else:
                    self.assertEqual(path.read_text(), fixture(email))

    def test_upgrade_both_orders(self):
        for active in (1, 2):
            with self.subTest(active=active):
                emails = [self.first, self.second] if active == 1 else [self.second, self.first]
                self.mapping.write_text(json.dumps(emails))
                legacy = self.store / "other.json"
                legacy.write_text(fixture(self.second))
                legacy.chmod(0o600)
                inode = legacy.stat().st_ino
                self.add("third@example.com")
                self.assertFalse(legacy.exists())
                migrated = self.store / f"account-{3-active}.json"
                self.assertEqual(migrated.stat().st_ino, inode)
                self.assertEqual(json.loads(self.mapping.read_text()), emails + ["third@example.com"])
                self.assertEqual(self.account(self.home), self.first)
                migrated.unlink()
                (self.store / "account-3.json").unlink()

    def test_reauthorize_only_requested_account(self):
        self.add(self.second)
        self.add("third@example.com")
        third = self.store / "account-3.json"
        third.write_text(fixture("third@example.com", age=DAY))
        self.other.write_text(fixture(self.second, age=DAY))
        self.add(self.second)
        self.assertEqual(self.other.read_text(), fixture(self.second))
        self.assertEqual(third.read_text(), fixture("third@example.com", age=DAY))
        self.assertEqual(json.loads(self.mapping.read_text()), [self.first, self.second, "third@example.com"])

    def test_failed_add_keeps_existing_numbers(self):
        self.add(self.second)
        original = self.mapping.read_bytes()
        replace = s.os.replace

        def fail_mapping(source, destination):
            if destination == self.mapping:
                raise OSError("Could not save the account list")
            replace(source, destination)

        with patch.object(s.os, "replace", side_effect=fail_mapping), self.assertRaises(OSError):
            self.add("third@example.com")
        self.assertEqual(self.mapping.read_bytes(), original)
        self.assertFalse((self.store / "account-3.json").exists())
        self.assertEqual(self.other.read_text(), fixture(self.second))

    def test_rename_failure_rolls_back(self):
        self.add(self.second)
        self.add("third@example.com")
        with patch.object(Path, "rename", side_effect=OSError), self.assertRaises(OSError):
            self.command("3")
        self.assertEqual(self.account(self.home), self.first)
        self.assertEqual(self.other.read_text(), fixture(self.second))
        self.assertEqual((self.store / "account-3.json").read_text(), fixture("third@example.com"))
        self.assertTrue(self.running)

    def test_renew_continues_after_failure(self):
        self.add(self.second)
        self.add("third@example.com")
        self.other.write_text(fixture(self.second, age=6*DAY))
        third = self.store / "account-3.json"
        third.write_text(fixture("third@example.com", age=6*DAY))
        self.refresh.side_effect = [TimeoutError("Timed out"), None]
        with self.assertRaisesRegex(RuntimeError, "Account 2 - Timed out"):
            self.renew()
        self.assertEqual(third.read_text(), fixture("third@example.com"))
        self.assertEqual(self.other.read_text(), fixture(self.second, age=6*DAY))
        self.assertEqual(self.active.read_text(), fixture(self.first))

    def test_invalid_or_missing_number(self):
        self.add(self.second)
        self.add("third@example.com")
        self.other.unlink()
        for number in ("0", "4", "2"):
            with self.assertRaises(RuntimeError):
                self.command(number)
        self.stop.assert_not_called()
        with patch("builtins.print") as output:
            self.command("status")
        output.assert_any_call(f"Account 1  {self.first}", "(active)")
        output.assert_any_call(f"Account 2  {self.second}", "(authorization required)")
        output.assert_any_call("Account 3  third@example.com", "")

    def test_fresh_switch_only_queries_cli_after_restart(self):
        self.add(self.second)
        with patch.object(s, "account", wraps=self.account) as read, patch.object(s, "start_app") as start:
            self.command("status")
            self.command("1")
            read.assert_not_called()
            start.side_effect = read.assert_not_called
            self.command("2")
            start.assert_called_once()
            read.assert_called_once_with(self.home)
        self.assertEqual(self.account(self.home), self.second)

    def test_missing_local_email_uses_cli_before_quit(self):
        self.add(self.second)
        data = json.loads(self.other.read_bytes())
        del data["tokens"]["id_token"]
        self.other.write_text(json.dumps(data))
        with patch.object(s, "account", return_value="wrong@example.com") as read:
            with self.assertRaisesRegex(RuntimeError, "Saved account does not match the target email"):
                self.command("2")
            read.assert_called_once()
        self.stop.assert_not_called()

    def test_active_changed_while_closing(self):
        self.add(self.second)
        self.stop.side_effect = lambda: self.active.write_text(fixture("changed@example.com"))
        with self.assertRaisesRegex(RuntimeError, "The active account changed"):
            self.command("2")
        self.assertEqual(self.other.read_text(), fixture(self.second))
        self.assertTrue(self.running)

    def test_roundtrip(self):
        self.setup_account()
        original = self.active.stat().st_ino
        self.command("2")
        self.assertEqual((self.store / "account-1.json").stat().st_ino, original)
        self.assertEqual(self.account(self.home), self.second)
        self.command("1")
        self.assertEqual(self.active.stat().st_ino, original)
        self.assertTrue(self.running)
        self.refresh.assert_not_called()

    def test_wrong_login(self):
        with self.assertRaisesRegex(RuntimeError, "Authorized email second@example.com does not match wrong@example.com"):
            self.setup_account("wrong@example.com")
        self.assertEqual(self.account(self.home), self.first)
        self.assertEqual(list(self.store.iterdir()), [])

    def test_preserve_configured_order_when_active_is_second(self):
        mapping = self.store / "accounts.json"
        mapping.write_text(json.dumps([self.second, self.first]))
        self.setup_account()
        self.assertEqual(json.loads(mapping.read_text()), [self.second, self.first])
        self.assertEqual((self.store / "account-1.json").read_text(), fixture(self.second))
        self.assertEqual(self.active.read_text(), fixture(self.first))

    def test_no_file_after_callback(self):
        with patch.object(s, "account", return_value=None), self.assertRaisesRegex(RuntimeError, "did not write credentials"):
            self.setup_account()
        self.assertFalse(self.other.exists())

    def test_missing_identity_after_callback(self):
        def login_only(home, login=False):
            if login:
                self.account(home, login=True)
        with patch.object(s, "account", side_effect=login_only), self.assertRaisesRegex(RuntimeError, "could not read the account"):
            self.setup_account()
        self.assertFalse(self.other.exists())

    def test_wrong_reauthorization_keeps_existing_backup(self):
        self.setup_account()
        old = self.other.read_bytes()
        self.login_email = self.first
        with self.assertRaisesRegex(RuntimeError, "Authorized email"):
            self.setup_account()
        self.assertEqual(self.other.read_bytes(), old)

    def test_cancel_login(self):
        self.setup_account("")
        self.assertFalse(self.other.exists())

    def test_bad_slot_before_quit(self):
        self.setup_account()
        self.other.write_text(fixture("wrong@example.com"))
        with self.assertRaises(RuntimeError):
            self.command("2")
        self.assertEqual(self.account(self.home), self.first)
        self.stop.assert_not_called()
        self.notify.assert_called_once()

    def test_bad_slot_rolls_back(self):
        self.setup_account()
        self.stop.side_effect = lambda: self.other.write_text(fixture("wrong@example.com"))
        with self.assertRaises(RuntimeError):
            self.command("2")
        self.assertEqual(self.account(self.home), self.first)
        self.assertEqual(self.other.read_text(), fixture("wrong@example.com"))
        self.assertTrue(self.running)

    def test_stop_failure(self):
        self.setup_account()
        self.stop.side_effect = RuntimeError
        with self.assertRaises(RuntimeError):
            self.command("2")
        self.assertEqual(self.account(self.home), self.first)

    def test_permissions(self):
        self.setup_account()
        self.other.chmod(0o644)
        with self.assertRaises(RuntimeError):
            self.command("2")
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
        self.command("2")
        self.assertEqual(self.active.read_text(), fixture(self.second))
        (self.store / "account-1.json").write_text(fixture(self.first, age=7*DAY))
        self.renew()
        self.refresh.assert_called_with(self.first)

    def test_failure_no_exchange(self):
        self.setup_account()
        original = fixture(self.second, age=6*DAY)
        self.other.write_text(original)
        self.refresh.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            self.command("2")
        self.assertEqual(self.other.read_text(), original)
        self.assertEqual(self.account(self.home), self.first)
        self.notify.assert_called_once()
        self.stop.assert_not_called()

    def test_unchanged_timestamp_is_not_success(self):
        self.setup_account()
        original = fixture(self.second, age=6*DAY)
        self.other.write_text(original)
        with patch.object(s, "account", return_value=self.second):
            with self.assertRaisesRegex(RuntimeError, "Could not confirm the refresh"):
                s.check_backup(self.other, self.second)
        self.assertEqual(self.other.read_text(), original)

    def test_cli_already_refreshed_on_read(self):
        self.setup_account()
        self.other.write_text(fixture(self.second, age=9*DAY))
        def refresh_on_read(home):
            (home / "auth.json").write_text(fixture(self.second))
            return self.second
        with patch.object(s, "account", side_effect=refresh_on_read) as read:
            s.check_backup(self.other, self.second)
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
