# Production pass 3 | 2026-12-11

## Recovered experiment 1 evidence

Source: https://github.com/Azimn/Agent-K1-K1/actions/runs/48431952773 . Both 135M CPU training jobs succeeded. The evidence archives were downloaded and all before/after transcripts inspected. This is a failed conversational baseline, not a successful character.

| Task | Base median ms | Trained median ms | Trained evaluation loss |
|---|---:|---:|---:|
| Micro | 3598.205 | 1956.366 | 3.1190 |
| Renderer | 1997.1635 | 579.465 | 3.1715 |

The cognitive benchmark includes silent initiative calls in its latency median, so its median is not a pure neural decoding measurement. The two jobs ran on separate CI workers; these figures are descriptive only, not a game performance comparison.

Actual recorded failures after training:

* Micro, "My computer crashes under load.": "I'm not sure what to do with you." repeated throughout the answer.
* Micro, "I'm making a game.": "I'm making a game."
* Renderer, "Are you human?": "I'm a human." repeated throughout the answer.
* Renderer, "My computer crashes under load.": "I'm not sure what to do with that."

Before training, the micro model often emitted the input JSON verbatim or continued it. After training, it frequently repeated generic phrases and self-description. Neither checkpoint qualifies for release. No human-quality claims are made.

## Corrective actions

The second experiment tests concise readable prompts (same formatter in training and runtime), repetition-aware decoding, an expanded authored corpus and four training epochs. These are bundled changes, not a controlled ablation, so any difference does not establish which change caused it. Novel probes are separate from the original scripted smoke test but are not a full blind evaluation. Both tasks report actual transcripts and mechanical failure flags, not invented human-likeness scores. New checkpoints have 30-day artifact retention; quantization and CPU/RAM validation remain required.

The social runtime now resolves "What do you think?" to a previously discussed topic and offers multiple substantive technical answers, instead of a generic opinion fallback. The workshop can recover an unfinished inspection after restart and report the actual observed result. Regression tests cover these changes.

## Remaining blockers

The current corpus is small, newly authored and not verified historical Kiki material. Training success is not a character acceptance gate. No upstream NPCEditor or FAtiMA implementation has been executed. The social policy has weak paraphrase coverage and the cognitive authored renderer is not yet good at free conversation. The next gate is direct transcript review, upstream comparative testing, and quantized deployment only for a candidate that actually speaks acceptably.
