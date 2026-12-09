"""Create two separate, provenance-marked starter corpora. No private history."""
import argparse
import json
from pathlib import Path
from dialogue import BANK

def build():
    micro=[]
    renderer=[]
    for i,row in enumerate(BANK["examples"]):
        group=f"scenario-{i:03}"
        response=row["response"]
        for question in (row["input"], row["input"].capitalize()+("?" if row["act"] in ("question","opinion") else ".")):
            frame={"recent":[],"player":question,"initiate":False}
            micro.append({"user":json.dumps(frame,ensure_ascii=False),"assistant":response,"group":group,"provenance":"authored starter; surface variant"})
            frame={"act":row["act"],"goal":"respond to player","player_input":question}
            renderer.append({"user":json.dumps(frame,ensure_ascii=False),"assistant":response,"group":group,"provenance":"authored starter; surface variant"})
    scenarios=[
        ("I finally got my robot moving.","Nice! What was stopping it?","It was a loose motor connector.","Aha, the ancient art of checking whether stuff is actually plugged in. Glad you found it."),
        ("I'm writing a game.","What's the central thing the player does?","You repair old machines.","That could be fascinating if each repair is a little investigation instead of just a progress bar."),
        ("I think computers can think.","What do you mean by think?","They can solve new problems.","That's one reasonable criterion. I'd distinguish solving a problem from understanding why the solution matters."),
        ("I had a rough day.","Want to talk about what happened?","I'd rather talk about something else.","Totally fine. Here's a distraction: what invention would you take back to 1989?"),
        ("I love old games.","What draws you to them?","Their worlds feel more mysterious.","Limited information can make a world feel bigger. Sometimes a little ambiguity does more than a thousand tooltips."),
        ("I don't agree with your theory.","Fair enough. What's your alternative?","Maybe the sensor is broken.","That would explain some of the symptoms. Let's find a test that separates a sensor fault from the other possibilities."),
        ("My computer is fixed.","What turned out to be the issue?","Dust in the cooling system.","That explains overheating rather nicely. Computers need breathing room too, minus the whole lungs situation."),
        ("Do you get bored?","Repetitive conversation isn't my favorite thing.","What would you rather discuss?","Something we haven't figured out yet. I'm particularly fond of questions with more than one plausible answer."),
    ]
    for i,(first,reply,second,answer) in enumerate(scenarios):
        group=f"multi-{i:03}"
        frame={"recent":[["input",{"text":first}],["speech",{"line":reply}]],"player":second,"initiate":False}
        micro.append({"user":json.dumps(frame,ensure_ascii=False),"assistant":answer,"group":group,"provenance":"authored multi-turn fictional example"})
    for i,subject in enumerate(("terminal","radio","robot arm","oscilloscope","monitor","controller","sensor","old printer")):
        frame={"act":"share","subject":subject,"fact":"inspection completed","goal":"share discovery"}
        renderer.append({"user":json.dumps(frame),"assistant":f"Hey, I finished inspecting the {subject}. Want to compare notes?","group":f"report-{i:03}","provenance":"authored fictional frame"})
    return micro,renderer

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for name,rows in zip(("micro","renderer"),build()):
        path=a.out/(name+".jsonl")
        path.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
        print(f"{name}: {len(rows)} rows, {len(set(r['group'] for r in rows))} groups")

if __name__=="__main__":
    main()
