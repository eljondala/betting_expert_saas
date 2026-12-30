import unittest

from app.services.ai_engine import BettingExpertAI


class BettingExpertAIImbalanceTests(unittest.TestCase):
    def test_analyze_match_imbalance_returns_structured_result(self) -> None:
        ai = BettingExpertAI(api_key=None)
        team1_data = {
            "name": "Team A",
            "rank": 2,
            "points": 78,
            "wins": 24,
            "losses": 4,
        }
        team2_data = {
            "name": "Team B",
            "rank": 16,
            "points": 41,
            "wins": 10,
            "losses": 18,
        }

        result = ai.analyze_match_imbalance(team1_data, team2_data)

        self.assertIn("desequilibre_valide", result)
        self.assertIn("score_confiance", result)
        self.assertIn("justification", result)
        self.assertTrue(result["desequilibre_valide"])
        self.assertGreaterEqual(result["score_confiance"], 1.0)
        self.assertLessEqual(result["score_confiance"], 10.0)


if __name__ == "__main__":
    unittest.main()
