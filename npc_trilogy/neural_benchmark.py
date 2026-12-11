"""Real CPU neural benchmark for a local causal checkpoint, with no HTTP server."""
import argparse
import json
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer
from benchmark import run

class HFModel:
    def __init__(self,path):
        self.tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
        self.model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True).eval()
    def generate(self,system,user):
        text=self.tok.apply_chat_template([{"role":"system","content":system},{"role":"user","content":user}],tokenize=False,add_generation_prompt=True)
        batch=self.tok(text,return_tensors="pt",add_special_tokens=False)
        with torch.inference_mode():
            result=self.model.generate(**batch,max_new_tokens=48,do_sample=False,repetition_penalty=1.15,no_repeat_ngram_size=4,pad_token_id=self.tok.eos_token_id)
        line=self.tok.decode(result[0,batch["input_ids"].shape[1]:],skip_special_tokens=True).strip()
        # Preserve failure evidence, rather than substituting authored dialogue.
        return line or "[empty neural response]"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",required=True)
    p.add_argument("--mode",choices=("micro","cognitive"),required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--novel",action="store_true")
    a=p.parse_args()
    torch.set_num_threads(2)
    result=run(a.mode,HFModel(a.model),novel=a.novel)
    result["checkpoint"]=a.model
    a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(a.mode,a.model,"median ms",result["median_ms"],"turns",len(result["transcript"]))
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
