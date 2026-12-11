"""Retrieval-first social dialogue policy. Curated text, not neural inference."""
import json
import re
import math
from pathlib import Path
from collections import Counter
BANK=json.loads((Path(__file__).parent/"dialogue_bank.json").read_text(encoding="utf-8"))
STOP=set("i me my you your it a an the is are was were do did does to of in and for on that this with have has had can could would should what how why about really very just".split())
def terms(text):
    return [w for w in re.findall(r"[a-z0-9]+",text.lower()) if w not in STOP]
def interpret(text,history):
    t=text.lower().strip()
    for act,pattern in [
        ("farewell",r"^(bye|goodbye|see you|gotta go)\b"),
        ("repair",r"\b(that's not what i meant|you misunderstood|i meant|not what i said)\b"),
        ("recall",r"\b(remember|last time|yesterday|earlier)\b"),
        ("distress",r"\b(sad|upset|worried|exhausted|rough day|overwhelmed)\b"),
        ("disagreement",r"\b(disagree|you're wrong|not true|don't think so)\b"),
        ("opinion",r"\b(do you (like|think|prefer)|your opinion|what do you think)\b"),
        ("gratitude",r"^(thanks|thank you)\b"),
        ("greeting",r"^(hi|hey|hello|good morning)[!. ]*$"),
    ]:
        if re.search(pattern,t): break
    else:
        act="question" if "?" in t else "disclosure"
    scores={name:len(set(terms(t))&set(words)) for name,words in BANK["topics"].items()}
    topic=max(scores,key=scores.get) if max(scores.values(),default=0)>0 else None
    if not topic and (re.search(r"\b(it|that|they|this|one)\b",t) or t.rstrip("?")=="what do you think"):
        topic=next((d.get("topic") for k,d in reversed(history) if k=="input" and d.get("topic")),None)
    if topic and act=="disclosure":
        act="technical" if topic in ("computing","science","robotics") else act
    return act,topic

class DialoguePolicy:
    def __init__(self,rng):
        self.rng=rng
        self.df=Counter(w for row in BANK["examples"] for w in set(terms(row["input"])))
    def reply(self,text,history,cartridge):
        act,topic=interpret(text,history)
        used={d.get("line") for k,d in history if k=="speech"}
        if act=="recall":
            old=next((d for k,d in reversed(history) if k=="input" and d.get("topic") and (topic is None or topic==d["topic"])),None)
            if old:
                # Refer only to a real recorded conversation, not an inferred memory.
                label=BANK["labels"][old["topic"]]
                return act,old["topic"],"We talked about "+label+". Did something new happen with that?"
            return act,topic,"I don't have that conversation in my notes. Can you remind me what we discussed?"
        # Generic follow-up refers to the last actual player statement.
        if text.lower().strip().rstrip("?")=="what do you think" and topic:
            previous=next((d.get("text","") for k,d in reversed(history) if k=="input" and d.get("topic")==topic),"")
            if previous:
                text=previous
                act="technical" if topic in ("computing","science","robotics") else "disclosure"
        query=set(terms(text))
        candidates=[]
        for row in BANK["examples"]:
            if row["act"]!=act or (row.get("topic") and row["topic"]!=topic):
                continue
            overlap=query&set(terms(row["input"]))
            if not overlap:
                continue
            score=sum(math.log(1+len(BANK["examples"])/(1+self.df[w])) for w in overlap)
            if row.get("topic")==topic and topic: score+=1
            if row["response"] in used: score-=8
            candidates.append((score,row["response"]))
        if candidates:
            best=max(candidates)
            if best[0]>=2:
                return act,topic,best[1]
        pool=BANK["fallbacks"].get(act,cartridge["dialogue"].get(act,cartridge["dialogue"]["disclosure"]))
        fresh=[line for line in pool if line not in used]
        return act,topic,self.rng.choice(fresh or pool)
