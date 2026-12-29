
import unittest
import pandas as pd
from unittest.mock import patch

from agents.data_profiling_agent import run_data_profiling_agent


class TestDataProfilingAgent(unittest.TestCase):

    def setUp(self):
        self.sample_df = pd.DataFrame({
            "product": ["Laptop", "Mouse", "Keyboard"],
            "quantity": [1, 2, 3],
            "price": [50000, 500, 1200]
        })

        self.sample_report = {
            "dataset_summary": "The dataset contains product sales information.",
            "data_quality_issues": ["No missing values identified."],
            "cleaning_recommendations": ["Check for duplicate records."],
            "analysis_questions": ["Which product sells the most?"]
        }

    @patch("agents.data_profiling_agent.generate_structured_response")
    @patch("agents.data_profiling_agent.build_profiling_prompt")
    def test_successful_profiling(self, mock_prompt, mock_ai):

        mock_prompt.return_value = "Test profiling prompt"
        mock_ai.return_value = self.sample_report

        result = run_data_profiling_agent(self.sample_df)

        self.assertEqual(result, self.sample_report)
        mock_prompt.assert_called_once()
        mock_ai.assert_called_once()

    def test_empty_dataframe(self):

        empty_df = pd.DataFrame()

        with self.assertRaises(ValueError):
            run_data_profiling_agent(empty_df)

    def test_none_dataframe(self):

        with self.assertRaises(ValueError):
            run_data_profiling_agent(None)


if __name__ == "__main__":
    unittest.main()
