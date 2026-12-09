"""Repeatable transcript collection, not an automated human-likeness score."""
import argparse
import json
import random
import tempfile
import time
import statistics
from pathlib import Path
from kiki_npc import State,SocialAutomaton,PersonaMicroModel,CognitivePuppet,LocalModel

SCENARIOS=[
    ("technical",["Hi!","My computer crashes under load.","What do you think?","That's not what I meant.","Do you remember the computer?"]),
    ("social",["Hello","I'm making a game.","Do you like video games?","I had a rough day.","Thank you"]),
    ("identity",["Who are you?","Are you human?","Do you like programming?","I disagree with you.","Goodbye"]),
]
def run(mode,model=None):
    records=[]
    with tempfile.TemporaryDirectory() as d:
        state=State(Path(d)/"bench.sqlite",mode)
        try:
            npc={"social":lambda:SocialAutomaton(state,random.Random(42)),
                 "micro":lambda:PersonaMicroModel(state,model),
                 "cognitive":lambda:CognitivePuppet(state,model)}[mode]()
            for player,turns in SCENARIOS:
                for text in turns:
                    start=time.perf_counter()
                    answer=npc.turn(player,text)
                    records.append({"scenario":player,"input":text,"output":answer,"ms":round((time.perf_counter()-start)*1000,3)})
                start=time.perf_counter()
                answer=npc.initiative(player)
                records.append({"scenario":player,"input":"[initiative]","output":answer,"ms":round((time.perf_counter()-start)*1000,3)})
        finally: state.close()
    return {"mode":mode,"neural":model is not None,"median_ms":statistics.median(r["ms"] for r in records),"transcript":records}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--micro-endpoint")
    p.add_argument("--renderer-endpoint")
    a=p.parse_args()
    results=[run("social"),run("cognitive",LocalModel(a.renderer_endpoint) if a.renderer_endpoint else None)]
    if a.micro_endpoint: results.append(run("micro",LocalModel(a.micro_endpoint)))
    a.out.write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf-8")
    for r in results: print(r["mode"],"median ms",r["median_ms"],"turns",len(r["transcript"]))
if __name__=="__main__": main()
