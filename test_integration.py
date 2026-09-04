"""
test_integration.py — End-to-End Pipeline & Integration Test Suite for Jarvis V2
Tests memory persistence, task tracking, plan decomposition, services, and routing.
"""

import unittest
from unittest.mock import patch, MagicMock
import os
import json
import time

import memory
import router
from agent import is_command_safe, decompose_task_into_plan
from services import system, weather, files, web_search, reminders

class TestJarvisIntegration(unittest.TestCase):

    def setUp(self):
        self.test_cat = "preferences"
        self.test_key = "test_framework"

    def tearDown(self):
        # Clean up test keys
        memory.delete_memory(self.test_cat, self.test_key)

    # ── 1. Memory Upsert & Atomic Write Integration ──
    def test_semantic_memory_upsert_and_atomic_write(self):
        # Add fact
        memory.add_memory(self.test_cat, self.test_key, "PyTorch")
        mem = memory.load_memory()
        self.assertIn(self.test_cat, mem)
        self.assertEqual(mem[self.test_cat][self.test_key]["value"], "PyTorch")

        # Update fact (Upsert)
        memory.add_memory(self.test_cat, self.test_key, "TensorFlow")
        mem_updated = memory.load_memory()
        self.assertEqual(mem_updated[self.test_cat][self.test_key]["value"], "TensorFlow")

    # ── 2. Persistent Task Memory Integration ──
    def test_task_memory_progress_tracking(self):
        task_name = "test_project_alpha"
        memory.update_task_progress(
            task_name=task_name,
            last_action="Built frontend layout",
            next_step="Connect database API",
            title="Alpha Project"
        )
        task_data = memory.load_task_memory()
        self.assertIn("test_project_alpha", task_data["tasks"])
        t = task_data["tasks"]["test_project_alpha"]
        self.assertEqual(t["last_action"], "Built frontend layout")
        self.assertEqual(t["next_step"], "Connect database API")

        # Verify task is injected into prompt block
        prompt_block = memory.format_memory_for_prompt()
        self.assertIn("Alpha Project", prompt_block)
        self.assertIn("Connect database API", prompt_block)

    # ── 3. Shell Command Allowlist & Security Model ──
    def test_agent_command_security_filter(self):
        safe_commands = [
            "mkdir C:\\Projects\\Test",
            "dir",
            "echo Hello World",
            "curl -O https://example.com/file.zip",
            "python --version",
            "pip list"
        ]
        for cmd in safe_commands:
            safe, reason = is_command_safe(cmd)
            self.assertTrue(safe, f"Expected safe command '{cmd}' but was blocked: {reason}")

        unsafe_commands = [
            "del /s /q C:\\*",
            "rmdir /s /q folder",
            "format D:",
            "powershell -c iex(New-Object Net.WebClient)",
            "echo 1; del important.txt",
            "mkdir test && format C:",
            "shutdown /s"
        ]
        for cmd in unsafe_commands:
            safe, reason = is_command_safe(cmd)
            self.assertFalse(safe, f"Expected unsafe command '{cmd}' to be blocked!")

    # ── 4. Hierarchical Plan Decomposition ──
    @patch("requests.post")
    def test_task_decomposition_planner(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "message": {
                "content": '["Open PowerPoint", "Select blank template", "Add title slide", "Save to Desktop"]'
            }
        }
        mock_post.return_value = mock_response

        plan = decompose_task_into_plan("Create a presentation on black holes")
        self.assertEqual(len(plan), 4)
        self.assertEqual(plan[0], "Open PowerPoint")
        self.assertEqual(plan[3], "Save to Desktop")

    # ── 5. System Diagnostics Service Integration ──
    def test_system_service_outputs(self):
        ram_text = system.get_ram_usage()
        self.assertIn("RAM usage", ram_text)
        self.assertIn("%", ram_text)

        bat_text = system.get_battery_status()
        self.assertTrue(any(term in bat_text for term in ["Battery", "power", "AC"]))

    # ── 6. Live Weather Service Integration ──
    @patch("requests.get")
    def test_weather_service_parsing(self, mock_get):
        mock_res = MagicMock()
        mock_res.status_code = 200
        mock_res.json.return_value = {
            "current_condition": [{"temp_C": "28", "FeelsLikeC": "30", "weatherDesc": [{"value": "Sunny"}], "humidity": "65"}],
            "nearest_area": [{"areaName": [{"value": "Mumbai"}]}]
        }
        mock_get.return_value = mock_res

        weather_text = weather.get_weather("Mumbai")
        self.assertIn("Mumbai", weather_text)
        self.assertIn("28°C", weather_text)
        self.assertIn("Sunny", weather_text)


if __name__ == "__main__":
    import os
    suite = unittest.TestLoader().loadTestsFromTestCase(TestJarvisIntegration)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    os._exit(0 if result.wasSuccessful() else 1)
