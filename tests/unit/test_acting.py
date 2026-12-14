import copy
import unittest
from pathlib import Path

from filmkit.acting import expression_tracks
from filmkit.plan import bake_stamps


class ExpressiveScore(unittest.TestCase):
    def setUp(self):
        self.score = dict(
            subtext="I need you to stay.",
            actions={"AU6.L": "cheek_l", "AU6.R": "cheek_r"},
            curves={"AU6.L": [[12, 0], [18, 0.4], [26, 0.1]], "AU6.R": [[12, 0], [20, 0.2]]},
        )
        self.shot = {
            "id": "wait",
            "in": 12,
            "out": 33,
            "acting": {"ani": "Hide the request."},
            "expressions": {"ani": self.score},
        }

    def test_separate_direction_and_performance(self):
        value = expression_tracks(self.shot)
        self.assertEqual(value["ani"]["cheek_l"][1], [18, 0.4])

        def identity():
            return bake_stamps(Path.cwd(), {}, self.shot)["expressions"]

        initial = identity()
        self.score["subtext"] = "Never let them see the ticket."
        self.assertEqual(initial, identity())
        self.score["curves"]["AU6.L"][1][1] = 0.35
        self.assertNotEqual(initial, identity())

    def test_no_invented_intent_or_cross_layer_keys(self):
        for name in ("mouth", "tip", "labiodental", "interdental", "blink_left", "look_up", "AU1", "cheek_l"):
            shot = copy.deepcopy(self.shot)
            shot["expressions"]["ani"]["actions"]["AU6.R"] = name
            with self.subTest(name=name), self.assertRaises(ValueError):
                expression_tracks(shot)
        for keys in (
            [[12, 0.2], [12, 0.1]],
            [[11, 0.2], [15, 0]],
            [[12, 0.2], [33, 0.4]],
            [[12, 0], [30, float("nan")]],
        ):
            self.score["curves"]["AU6.L"] = keys
            with self.assertRaises(ValueError):
                expression_tracks(self.shot)
        self.shot["acting"] = {}
        with self.assertRaisesRegex(ValueError, "intent"):
            expression_tracks(self.shot)
