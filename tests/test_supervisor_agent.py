
import unittest
from unittest.mock import patch

from agents.supervisor_agent import choose_agent


class TestSupervisorAgent(unittest.TestCase):

    def test_cleaning_request(self):

        result = choose_agent(
            "Remove duplicate rows"
        )

        self.assertEqual(
            result["selected_agent"],
            "cleaning"
        )

    def test_sql_request(self):

        result = choose_agent(
            "Calculate total sales using SQL"
        )

        self.assertEqual(
            result["selected_agent"],
            "sql"
        )

    def test_analytics_request(self):

        result = choose_agent(
            "Find sales trends"
        )

        self.assertEqual(
            result["selected_agent"],
            "analytics"
        )

    @patch("agents.supervisor_agent.generate_ai_response")
    def test_ollama_fallback(self, mock_ai):

        mock_ai.return_value = """
        {
            "selected_agent": "analytics",
            "routing_reason": "The user requested business insights."
        }
        """

        result = choose_agent(
            "What should I investigate next?"
        )

        self.assertEqual(
            result["selected_agent"],
            "analytics"
        )

        mock_ai.assert_called_once()

    def test_empty_request(self):

        with self.assertRaises(ValueError):
            choose_agent("")


if __name__ == "__main__":
    unittest.main()
