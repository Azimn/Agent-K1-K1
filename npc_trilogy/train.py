"""Supervised causal-LM fine tuning of Kiki dialogue or structured intent rendering.

Run offline with a downloaded model directory. Training is opt-in; no hub uploads.
Input JSONL rows: {"user": "...", "assistant": "...", "group": "scenario-id"}.
"""
import argparse
import json
from pathlib import Path
import random

def load_rows(path):
    rows=[]
    for i,line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(),1):
        if not line.strip():
            continue
        row=json.loads(line)
        if not all(isinstance(row.get(k),str) and row[k].strip() for k in ("user","assistant","group")):
            raise ValueError(f"Missing user, assistant or group on line {i}")
        rows.append(row)
    return rows

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--base",required=True,help="Local downloaded causal model directory")
    p.add_argument("--data",required=True)
    p.add_argument("--out",required=True)
    p.add_argument("--task",choices=("micro","renderer"),required=True)
    p.add_argument("--epochs",type=float,default=2)
    p.add_argument("--max-length",type=int,default=512)
    p.add_argument("--allow-small-smoke-test",action="store_true")
    args=p.parse_args()
    from datasets import Dataset
    from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments
    import torch
    rows=load_rows(args.data)
    groups=sorted(set(r["group"] for r in rows))
    if len(groups)<2 or (len(rows)<50 and not args.allow_small_smoke_test):
        raise ValueError("Need at least two independent groups and 50 examples; use smoke-test flag only to verify tooling.")
    random.Random(42).shuffle(groups)
    val=set(groups[:max(1,len(groups)//5)])
    tok=AutoTokenizer.from_pretrained(args.base,local_files_only=True)
    if not tok.chat_template:
        raise ValueError("Use a local instruction model with a chat template")
    if tok.pad_token_id is None:
        tok.pad_token=tok.eos_token
    cartridge=json.loads((Path(__file__).parent/"character.json").read_text())
    system=cartridge["voice"]
    if args.task=="renderer":
        system+=" Render only the supplied intention; do not invent facts or completed actions."
    def encode(row):
        messages=[{"role":"system","content":system},{"role":"user","content":row["user"]}]
        prefix=tok.apply_chat_template(messages,tokenize=True,add_generation_prompt=True)
        full=tok.apply_chat_template(messages+[{"role":"assistant","content":row["assistant"]}],tokenize=True,add_generation_prompt=False)
        if full[:len(prefix)]!=prefix or len(full)>args.max_length or len(full)<=len(prefix):
            raise ValueError("Unsupported template prefix or example exceeds max-length; fix corpus instead of silently dropping response tokens.")
        return {"input_ids":full,"labels":[-100]*len(prefix)+full[len(prefix):]}
    def collate(batch):
        n=max(len(r["input_ids"]) for r in batch)
        return {"input_ids":torch.tensor([r["input_ids"]+[tok.pad_token_id]*(n-len(r["input_ids"])) for r in batch]),
                "attention_mask":torch.tensor([[1]*len(r["input_ids"])+[0]*(n-len(r["input_ids"])) for r in batch]),
                "labels":torch.tensor([r["labels"]+[-100]*(n-len(r["labels"])) for r in batch])}
    train=Dataset.from_list([encode(r) for r in rows if r["group"] not in val])
    eval_=Dataset.from_list([encode(r) for r in rows if r["group"] in val])
    model=AutoModelForCausalLM.from_pretrained(args.base,local_files_only=True)
    cfg=TrainingArguments(output_dir=args.out,num_train_epochs=args.epochs,per_device_train_batch_size=1,
                          gradient_accumulation_steps=8,learning_rate=5e-5,eval_strategy="epoch",
                          save_strategy="epoch",logging_steps=5,report_to=[],seed=42)
    trainer=Trainer(model=model,args=cfg,train_dataset=train,eval_dataset=eval_,data_collator=collate)
    trainer.train()
    trainer.save_model(args.out)
    tok.save_pretrained(args.out)
    print(trainer.evaluate())

if __name__=="__main__":
    main()
