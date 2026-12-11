"""Tiny host-driven world: physical device inspection is separate from speech."""
import argparse
import json
from pathlib import Path
from kiki_npc import State,CognitivePuppet

DEVICES={
    "terminal":{"power_connected":False,"fuse_ok":True},
    "radio":{"power_connected":True,"fuse_ok":False},
    "monitor":{"power_connected":True,"fuse_ok":True},
}

class Workshop:
    def __init__(self,state):
        self.state=state
        self.npc=CognitivePuppet(state)
        with state.db:
            state.db.execute("CREATE TABLE IF NOT EXISTS workshop_devices (player TEXT, subject TEXT, power INTEGER, fuse INTEGER, PRIMARY KEY(player,subject))")

    def populate(self,player):
        for name,device in DEVICES.items():
            with self.state.db:
                self.state.db.execute("INSERT OR IGNORE INTO workshop_devices VALUES(?,?,?,?)",(player,name,int(device["power_connected"]),int(device["fuse_ok"])))
            known={d["subject"] for k,d in self.state.durable_events(player) if k=="world" and d["event"]=="novel_device"}
            if name not in known:
                self.npc.observe(player,"novel_device",name)

    def inspect(self,player,subject):
        row=self.state.db.execute("SELECT power,fuse FROM workshop_devices WHERE player=? AND subject=?",(player,subject)).fetchone()
        if row is None:
            return None
        if not row[0]:
            return "The power connector is disconnected."
        if not row[1]:
            return "The fuse has failed."
        return "The connector and fuse are both intact."

    def step(self,player,player_present=False):
        # Recover an inspection dispatched before a host restart, if no outcome exists.
        events=self.state.durable_events(player)
        pending={d["subject"]:d["status"] for k,d in events if k=="intention"}
        completed={d["subject"] for k,d in events if k=="world" and d["event"]=="inspection_complete"}
        for subject,status in pending.items():
            if status=="investigate" and subject not in completed:
                finding=self.inspect(player,subject)
                if finding is not None:
                    self.npc.observe(player,"inspection_complete",subject,finding=finding)
        action=self.npc.tick(player)
        if action and action["action"]=="inspect":
            finding=self.inspect(player,action["subject"])
            if finding is not None:
                self.npc.observe(player,"inspection_complete",action["subject"],finding=finding)
        speech=self.npc.initiative(player) if player_present else None
        return {"action":action,"speech":speech}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--save",type=Path,default=Path("kiki-workshop.sqlite"))
    p.add_argument("--steps",type=int,default=8)
    a=p.parse_args()
    s=State(a.save,"cognitive")
    try:
        world=Workshop(s)
        world.populate("demo")
        for i in range(a.steps):
            print(json.dumps(world.step("demo",player_present=i>=a.steps//2),ensure_ascii=False))
    finally: s.close()

if __name__=="__main__":main()
