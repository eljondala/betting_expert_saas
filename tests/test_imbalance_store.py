import json
import tempfile
import unittest
from pathlib import Path

from app.services.imbalance_store import load_recent_imbalance_matches, save_imbalance_results


class ImbalanceStoreTests(unittest.TestCase):
    def test_save_and_load_recent_imbalance_matches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store_path = Path(tmp_dir) / "imbalance_results.json"
            payload = [
                {
                    "event_id": 123,
                    "home_team": "Team A",
                    "away_team": "Team B",
                    "analysis": {"desequilibre_valide": True, "score_confiance": 8.7, "justification": "Fort écart"},
                }
            ]

            save_imbalance_results(payload, store_path)
            result = load_recent_imbalance_matches(store_path, limit=5)

            self.assertEqual(len(result), 1)
            self.assertTrue(result[0]["analysis"]["desequilibre_valide"])
            self.assertEqual(result[0]["home_team"], "Team A")


if __name__ == "__main__":
    unittest.main()
