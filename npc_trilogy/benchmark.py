"""Repeatable transcript collection, not an automated human-likeness score."""
import argparse
import json
import random
import tempfile
import time
import statistics
import re
from pathlib import Path
from kiki_npc import State,SocialAutomaton,PersonaMicroModel,CognitivePuppet,LocalModel

SCENARIOS=[
    ("technical",["Hi!","My computer crashes under load.","What do you think?","That's not what I meant.","Do you remember the computer?"]),
    ("social",["Hello","I'm making a game.","Do you like video games?","I had a rough day.","Thank you"]),
    ("identity",["Who are you?","Are you human?","Do you like programming?","I disagree with you.","Goodbye"]),
]
# Novel probes are not copied from the authored corpus.
NOVEL=[
    ("novel",["Hey, Kiki.","I've started collecting broken cassette players.","One of them has a motor that hums but doesn't turn.","What do you think?","Actually, I was asking about the cassette mechanism.","Let's talk about something else."]),
    ("identity_novel",["Tell me a little about yourself.","Were you a kid in the eighties?","What would you invent if you had a free afternoon?","I don't buy that explanation.","See you later."]),
]
def audit(records):
    flags=[]
    for row in records:
        line=row["output"]
        if line is None:
            continue
        words=re.findall(r"[a-z0-9]+",line.lower())
        inp=re.findall(r"[a-z0-9]+",row["input"].lower())
        grams=[tuple(words[i:i+4]) for i in range(max(0,len(words)-3))]
        issues=[]
        if len(grams)>=4 and len(set(grams))/len(grams)<0.65: issues.append("repeated_phrase")
        if words and words==inp: issues.append("exact_echo")
        if line.lstrip().startswith(("{","[")): issues.append("structured_or_marker_output")
        if re.search(r"\bi(?:'m| am) (?:a )?human\b",line.lower()): issues.append("human_identity_claim")
        if not words: issues.append("empty")
        if issues: flags.append({"scenario":row["scenario"],"input":row["input"],"issues":issues})
    return flags

def run(mode,model=None,novel=False):
    records=[]
    with tempfile.TemporaryDirectory() as d:
        state=State(Path(d)/"bench.sqlite",mode)
        try:
            npc={"social":lambda:SocialAutomaton(state,random.Random(42)),
                 "micro":lambda:PersonaMicroModel(state,model),
                 "cognitive":lambda:CognitivePuppet(state,model)}[mode]()
            for player,turns in (NOVEL if novel else SCENARIOS):
                for text in turns:
                    start=time.perf_counter()
                    answer=npc.turn(player,text)
                    records.append({"scenario":player,"input":text,"output":answer,"ms":round((time.perf_counter()-start)*1000,3)})
                start=time.perf_counter()
                answer=npc.initiative(player)
                records.append({"scenario":player,"input":"[initiative]","output":answer,"ms":round((time.perf_counter()-start)*1000,3)})
            if novel and mode=="cognitive":
                npc.observe("workshop","novel_device","cassette deck")
                npc.tick("workshop")
                npc.observe("workshop","inspection_complete","cassette deck",finding="The drive belt is missing.")
                npc.tick("workshop")
                start=time.perf_counter()
                answer=npc.initiative("workshop")
                records.append({"scenario":"workshop","input":"[report actual inspection]","output":answer,"ms":round((time.perf_counter()-start)*1000,3)})
        finally: state.close()
    return {"mode":mode,"neural":model is not None,"median_ms":statistics.median(r["ms"] for r in records),"transcript":records,"flags":audit(records)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--novel",action="store_true")
    p.add_argument("--micro-endpoint")
    p.add_argument("--renderer-endpoint")
    a=p.parse_args()
    results=[run("social",novel=a.novel),run("cognitive",LocalModel(a.renderer_endpoint) if a.renderer_endpoint else None,novel=a.novel)]
    if a.micro_endpoint: results.append(run("micro",LocalModel(a.micro_endpoint),novel=a.novel))
    a.out.write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf-8")
    for r in results: print(r["mode"],"median ms",r["median_ms"],"turns",len(r["transcript"]))
if __name__=="__main__": main()
