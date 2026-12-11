import random
import tempfile
import unittest
from pathlib import Path
from kiki_npc import State, SocialAutomaton, PersonaMicroModel, CognitivePuppet, LocalModel, bounded_frame
from build_corpus import build
from benchmark import run
import json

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

    def test_social_specific_answer_and_repair(self):
        npc=SocialAutomaton(self.state("social"),random.Random(2))
        self.assertIn("function",npc.turn("a","What is recursion?"))
        self.assertIn("computing",npc.turn("a","Do you remember recursion?"))
        self.assertIn("misunderstood",npc.turn("a","That's not what I meant.").lower())

    def test_durable_investigation_after_unrelated_events(self):
        state=self.state("cognitive")
        npc=CognitivePuppet(state)
        npc.observe("a","novel_device","terminal")
        npc.tick("a")
        for i in range(220):
            state.add("a","input",text=str(i))
        npc=CognitivePuppet(state)
        npc.observe("a","inspection_complete","terminal")
        self.assertEqual(npc.tick("a")["action"],"prepare_report")
        self.assertIn("terminal",npc.initiative("a"))
        self.assertIsNone(npc.initiative("a"))

    def test_reject_unscheduled_completion_and_competing_task(self):
        npc=CognitivePuppet(self.state("cognitive"))
        with self.assertRaises(ValueError):
            npc.observe("a","inspection_complete","radio")
        npc.observe("a","novel_device","radio")
        npc.tick("a")
        npc.observe("a","novel_device","terminal")
        self.assertIsNone(npc.tick("a"))
        npc.observe("a","inspection_complete","radio")
        self.assertEqual(npc.tick("a")["action"],"prepare_report")
        self.assertEqual(npc.tick("a")["subject"],"terminal")

    def test_context_bound_and_training_corpora(self):
        frame=bounded_frame([("input",{"text":"x"*500})]*20,"z"*900)
        self.assertLessEqual(len(json.dumps(frame,ensure_ascii=False)),1600)
        for rows in build():
            self.assertGreaterEqual(len(rows),50)
            self.assertTrue(all("provenance" in row for row in rows))
            self.assertGreater(len({row["group"] for row in rows}),10)

    def test_transcript_benchmark(self):
        result=run("social")
        self.assertEqual(len(result["transcript"]),18)
        self.assertGreaterEqual(result["median_ms"],0)

    def test_workshop_independent_activity(self):
        from workshop import Workshop
        state=self.state("cognitive")
        world=Workshop(state)
        world.populate("a")
        self.assertEqual(world.step("a")["action"]["action"],"inspect")
        self.assertIsNone(world.step("a")["speech"])
        world=Workshop(state)
        result=world.step("a",player_present=True)
        self.assertIn("connector",result["speech"].lower())
        self.assertIsNone(world.npc.initiative("b"))

    def test_prompt_contract_and_novel_probes(self):
        from prompts import training_prompt, micro_prompt, MICRO_SYSTEM
        from benchmark import audit
        frame={"recent":[["input",{"text":"I found a motor."}],["speech",{"line":"Interesting."}]],"player":"It hums.","initiate":False}
        self.assertEqual(training_prompt("micro",json.dumps(frame)),(MICRO_SYSTEM,micro_prompt(frame)))
        self.assertIn("Player: It hums.",micro_prompt(frame))
        self.assertEqual(audit([{"scenario":"test","input":"hello","output":"hello"}])[0]["issues"],["exact_echo"])
        result=run("cognitive",novel=True)
        self.assertIn("drive belt is missing",result["transcript"][-1]["output"])

    def test_workshop_recovers_dispatch(self):
        from workshop import Workshop
        state=self.state("cognitive")
        world=Workshop(state)
        world.populate("a")
        action=world.npc.tick("a")
        self.assertEqual(action["action"],"inspect")
        result=Workshop(state).step("a",player_present=True)
        self.assertEqual(result["action"]["action"],"prepare_report")
        self.assertIn(action["subject"],result["speech"])
        self.assertIn(world.inspect("a",action["subject"]),result["speech"])

    def test_social_followup_and_repeated_question(self):
        npc=SocialAutomaton(self.state("social"),random.Random(7))
        first=npc.turn("a","My computer crashes under load.")
        second=npc.turn("a","What do you think?")
        self.assertNotEqual(first,second)
        self.assertTrue(any(w in second.lower() for w in ("load","power","workload","temperatures","parts")))

if __name__=="__main__":
    unittest.main()
