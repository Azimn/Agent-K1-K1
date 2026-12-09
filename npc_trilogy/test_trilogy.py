import random
import tempfile
import unittest
from pathlib import Path
from kiki_npc import State, SocialAutomaton, PersonaMicroModel, CognitivePuppet, LocalModel

class RecordingModel:
    def __init__(self):
        self.calls=[]
    def generate(self, system, user):
        self.calls.append((system,user))
        return "Test response"

class TrilogyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"npc.sqlite"
        self.addCleanup(self.tmp.cleanup)
    def state(self,mode):
        s=State(self.path,mode)
        self.addCleanup(s.close)
        return s
    def test_social_nongenerative_variation(self):
        npc=SocialAutomaton(self.state("social"),random.Random(1))
        lines=[npc.turn("a","hello") for _ in range(3)]
        self.assertEqual(len(set(lines)),3)
        self.assertIsNotNone(npc.initiative("a"))
        self.assertIsNone(npc.initiative("a"))
    def test_micro_context_and_neural_path(self):
        model=RecordingModel()
        npc=PersonaMicroModel(self.state("micro"),model)
        npc.turn("a","I like circuit boards")
        npc.turn("a","What do you think?")
        self.assertIn("circuit boards",model.calls[-1][1])
        self.assertEqual(len(model.calls),2)
    def test_cognitive_persistence_and_world_gate(self):
        npc=CognitivePuppet(self.state("cognitive"))
        npc.observe("a","novel_device","terminal")
        self.assertEqual(npc.tick("a"),{"action":"inspect","subject":"terminal"})
        self.assertIsNone(npc.initiative("a"))
        npc.observe("a","inspection_complete","terminal")
        self.assertEqual(npc.tick("a")["action"],"prepare_report")
        resumed=CognitivePuppet(self.state("cognitive"))
        self.assertIn("terminal",resumed.initiative("a"))
        self.assertIsNone(resumed.initiative("a"))
    def test_cognitive_neural_receives_intention(self):
        model=RecordingModel()
        npc=CognitivePuppet(self.state("cognitive"),model)
        npc.observe("a","novel_device","terminal")
        npc.tick("a")
        npc.observe("a","inspection_complete","terminal")
        npc.tick("a")
        npc.initiative("a")
        self.assertIn("share discovery",model.calls[0][1])
    def test_mode_and_player_isolation(self):
        self.state("social").add("a","input",text="private example")
        self.assertEqual(self.state("micro").events("a"),[])
        self.assertEqual(self.state("social").events("b"),[])
    def test_nonlocal_model_rejected(self):
        for url in ("https://example.com","http://example.com","http://127.0.0.1@example.com","http://localhost/path"):
            with self.assertRaises(ValueError):
                LocalModel(url)

if __name__=="__main__":
    unittest.main()
