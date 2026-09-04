"""
test_router.py — Automated Test Suite for Jarvis Command Routing & Safety Gates
Run via: python test_router.py or pytest
"""

import unittest
from unittest.mock import patch
import time
from router import fast_route
import computer

class TestJarvisRouter(unittest.TestCase):

    def setUp(self):
        computer._pending_confirmation = None
        computer._pending_confirmation_time = 0

    # ── Tier 1: Power Safety State Machine & Expiration ──
    @patch("subprocess.run")
    def test_shutdown_confirmation_flow(self, mock_sub):
        # 1. Trigger
        res = fast_route("shutdown my pc")
        self.assertIsNotNone(res)
        self.assertEqual(res["type"], "direct_service")
        self.assertIn("Are you sure", res["result"])
        self.assertEqual(computer._pending_confirmation, "shutdown")

        # 2. Confirm
        confirm_res = fast_route("yes shutdown")
        self.assertIsNotNone(confirm_res)
        self.assertIn("Shutting down in 10 seconds", confirm_res["result"])
        self.assertIsNone(computer._pending_confirmation)
        mock_sub.assert_called_with(["shutdown", "/s", "/t", "10"])

    @patch("subprocess.run")
    def test_shutdown_cancellation_flow(self, mock_sub):
        # 1. Trigger
        fast_route("shutdown the computer")
        self.assertEqual(computer._pending_confirmation, "shutdown")

        # 2. Cancel
        cancel_res = fast_route("cancel")
        self.assertIsNotNone(cancel_res)
        self.assertIn("Power action cancelled", cancel_res["result"])
        self.assertIsNone(computer._pending_confirmation)
        mock_sub.assert_called_with(["shutdown", "/a"])

    @patch("subprocess.run")
    def test_restart_confirmation_flow(self, mock_sub):
        # 1. Trigger
        res = fast_route("restart the pc")
        self.assertIsNotNone(res)
        self.assertIn("Are you sure you want to restart", res["result"])
        self.assertEqual(computer._pending_confirmation, "restart")

        # 2. Confirm
        confirm_res = fast_route("confirm restart")
        self.assertIsNotNone(confirm_res)
        self.assertIn("Restarting in 10 seconds", confirm_res["result"])
        self.assertIsNone(computer._pending_confirmation)
        mock_sub.assert_called_with(["shutdown", "/r", "/t", "10"])

    def test_stale_confirmation_expiration(self):
        # Trigger
        fast_route("shutdown")
        self.assertEqual(computer._pending_confirmation, "shutdown")

        # Artificially age the timestamp beyond 30s
        computer._pending_confirmation_time = time.time() - 35

        # Try to confirm after expiration
        expired_res = fast_route("yes shutdown")
        self.assertIn("expired", expired_res["result"].lower())
        self.assertIsNone(computer._pending_confirmation)

    # ── Tier 2: Instant OS Commands ──
    def test_instant_time_and_date(self):
        for phrase in ["what's the time", "tell me time", "bhai time kya hua", "kitne baje"]:
            res = fast_route(phrase)
            self.assertIsNotNone(res, f"Failed for '{phrase}'")
            self.assertIn("It is", res["result"])

        for phrase in ["what is the date", "today's date", "aaj kya date hai"]:
            res = fast_route(phrase)
            self.assertIsNotNone(res, f"Failed for '{phrase}'")
            self.assertIn("Today is", res["result"])

    @patch("subprocess.run")
    def test_instant_volume(self, mock_sub):
        for phrase in ["volume up", "louder", "awaaz badhao", "volume down", "mute", "check volume"]:
            res = fast_route(phrase)
            self.assertIsNotNone(res, f"Failed for '{phrase}'")

    @patch("pyautogui.screenshot")
    def test_instant_screen_actions(self, mock_shot):
        self.assertIsNotNone(fast_route("take a screenshot"))
        self.assertIsNotNone(fast_route("screenshot le lo"))

    # ── Tier 3: Deterministic Services ──
    @patch("psutil.cpu_percent", return_value=15.0)
    def test_hardware_monitoring(self, mock_cpu):
        ram_res = fast_route("what's my ram usage")
        self.assertIsNotNone(ram_res)
        self.assertIn("RAM usage", ram_res["result"])

        battery_res = fast_route("check battery")
        self.assertIsNotNone(battery_res)
        self.assertIn("Battery", battery_res["result"])

        cpu_res = fast_route("how much cpu")
        self.assertIsNotNone(cpu_res)
        self.assertIn("CPU usage", cpu_res["result"])

    def test_timers_and_reminders(self):
        timer_res = fast_route("set a timer for 5 minutes")
        self.assertIsNotNone(timer_res)
        self.assertIn("Timer set for 5 minutes", timer_res["result"])

        rem_res = fast_route("remind me at 8 PM to study DSA")
        self.assertIsNotNone(rem_res)
        self.assertIn("reminder", rem_res["result"].lower())

    # ── Tier 4: Fast App & Website Launches (Mocked Execution) ──
    @patch("computer.open_app", return_value="Opening app, Sir.")
    def test_app_and_website_launches(self, mock_open):
        for app in ["open youtube", "open vs code", "open chrome", "notepad kholo"]:
            res = fast_route(app)
            self.assertIsNotNone(res, f"Failed for '{app}'")
            self.assertEqual(res["type"], "direct_service")

    # ── Tier 5: Multi-Step Agent Triggers ──
    def test_agent_triggers(self):
        compound_tasks = [
            "open youtube and play a song",
            "search youtube for python tutorials",
            "make a ppt on black holes",
            "write an email to professor"
        ]
        for task in compound_tasks:
            res = fast_route(task)
            self.assertIsNotNone(res, f"Failed for '{task}'")
            self.assertEqual(res["type"], "agent_task", f"Expected agent_task for '{task}'")

    # ── Tier 6: Conversational Fallback ──
    def test_conversational_fallback(self):
        chats = [
            "what is quantum physics",
            "tell me a story about space",
            "who was Albert Einstein",
            "how are you today"
        ]
        for chat in chats:
            res = fast_route(chat)
            self.assertIsNone(res, f"Chat '{chat}' should return None to fallback to LLaMA")


if __name__ == "__main__":
    import os
    suite = unittest.TestLoader().loadTestsFromTestCase(TestJarvisRouter)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    os._exit(0 if result.wasSuccessful() else 1)
