# K1-K1 NPC Trilogy | Production kickoff

Three independent text-only experimental runtimes, not a finished NPC product. No companion database, credentials, Hermes tools or private conversations are loaded.

## Run (Python 3.10+)

From the repository root:

```sh
python npc_trilogy/kiki_npc.py social
python npc_trilogy/kiki_npc.py cognitive
python -m unittest discover -s npc_trilogy -p "test_*.py" -v
```

The social engine uses a small authored dialogue bank, lightweight classification, response cooldown and explicit initiative. It is a baseline, not full open-domain dialogue.

For the micro engine, start a compatible local llama.cpp chat server with a separately obtained GGUF (e.g. SmolLM2 135M Instruct), bound to 127.0.0.1, CPU only:

```sh
llama-server -m /path/to/model.gguf --host 127.0.0.1 --port 8080 -ngl 0 -c 1024
python npc_trilogy/kiki_npc.py micro
python npc_trilogy/kiki_npc.py cognitive --neural
```

Model weights are not included; the micro engine deliberately reports failures instead of masquerading as neural generation. An untuned base model is a baseline, not a trained Kiki.

In cognitive mode, try:

```text
/observe novel_device terminal
/tick
/initiative
/observe inspection_complete terminal
/tick
/initiative
/initiative
```

The world supplies the inspection completion event. The cognitive engine does not pretend it performed an action merely because it planned one. The CLI is a stand-in for the game event adapter. All runtime modes share a schema but isolate events by mode and player ID. Use a separate --save path for each independent game instance. /initiative and /tick are explicit host calls, not autonomous background threads.

## Train the two neural variants

Use a dedicated environment with Python, torch, datasets and transformers (4.51 or newer); download a compatible local checkpoint separately. The provided script performs supervised causal-LM fine tuning with assistant-only loss and grouped holdout. Supply a curated JSONL corpus of user, assistant and group fields; micro inputs should mirror the runtime JSON recent/player/initiate frame, renderer inputs should mirror act/goal/player_input or share frames. The two tasks require separate output directories and datasets. The initial authored response bank is not a validated training corpus.

```sh
python npc_trilogy/train.py --base /path/to/local-model --data micro.jsonl --out models/kiki-micro --task micro
python npc_trilogy/train.py --base /path/to/local-model --data renderer.jsonl --out models/kiki-renderer --task renderer
```

The trainer is not yet execution-verified. Convert the trained checkpoint with the matching llama.cpp convert_hf_to_gguf.py and quantize using llama-quantize. Test unquantized and quantized outputs independently.

## Production gates

| Track | Initial deliverable | Next required gate |
|---|---|---|
| Social Automaton | Authored selection and initiative | Run NPCEditor or comparable upstream baseline; expand corpus and classifier, topic tracking and repair; multi-turn human evaluation |
| Persona MicroModel | Local inference path with bounded history; SFT entry point | Recover approved historical examples, build held-out multi-turn corpus, train and compare 90M/135M/270M models; measure actual dialogue |
| Cognitive Puppet | Persisted event-to-intention-to-speech loop | Evaluate FAtiMA upstream; add appraisal, competing motives, independent task execution and durable intention projection; train structured renderer |
| Shared | Identity seed, state isolation, unit checks | Audit historical corpus, prevent private data export, measure RSS/latency/frame times under game load, blinded human tests |

References: [NPCEditor](https://aclanthology.org/L10-1449/), [Chirpy Cardinal](https://github.com/stanfordnlp/chirpycardinal), [Versu](https://emshort.blog/2013/02/26/versu-conversation-implementation/), [Distil NPC](https://github.com/distil-labs/Distil-NPCs), [SmolLM2](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct), [FAtiMA](https://github.com/GAIPS/FAtiMA-Toolkit), [llama.cpp](https://github.com/ggml-org/llama.cpp), [Kiki-Mind](https://github.com/Azimn/Kiki-Mind).

No external donor implementation has been integrated or tested in this kickoff. No trained checkpoint or conversational quality claim is made.
