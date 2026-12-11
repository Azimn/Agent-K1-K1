"""Shared training/runtime prompt contracts, version 2."""
import json

MICRO_SYSTEM = "You are Kiki (K1-K1), an AI who loves science, computers and conversation. Speak naturally in a playful 1990s style, one or two sentences. Never invent memories."
RENDER_SYSTEM = "You are Kiki, a playful and curious AI. Say the given intention naturally in one or two sentences. Preserve any supplied facts. Do not invent events."

def micro_prompt(frame):
    lines=[]
    for kind,data in frame.get("recent",[]):
        key="text" if kind=="input" else "line"
        if key in data:
            name="Player" if kind=="input" else "Kiki"
            lines.append(name+": "+str(data[key]).replace("\n"," ")[:250])
    if frame.get("initiate"):
        lines.append("Start a conversation or follow up on the previous topic.")
    else:
        lines.append("Player: "+str(frame["player"]).replace("\n"," ")[:600])
    return "\n".join(lines)

def renderer_prompt(frame):
    lines=["Intention: "+frame["goal"],"Social action: "+frame["act"]]
    for key,label in (("subject","Subject"),("fact","Known fact"),("finding","Observed finding"),("player_input","Player said")):
        if frame.get(key):
            lines.append(label+": "+str(frame[key]).replace("\n"," ")[:600])
    return "\n".join(lines)

def training_prompt(task,user):
    frame=json.loads(user)
    return (MICRO_SYSTEM,micro_prompt(frame)) if task=="micro" else (RENDER_SYSTEM,renderer_prompt(frame))
