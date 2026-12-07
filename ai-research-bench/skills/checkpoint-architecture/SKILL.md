---
name: checkpoint-architecture
description: Explore a checkpoint's architecture, compare two designs, or measure a custom decoder or shared-weight Qwen2 loop in Harkness and AI Research Bench.
---

Open `/architecture` in Harkness or **Harkness research → Architecture** in AI Research Workbench. Select a checkpoint, then a component, to see what the component does and which configuration fields or tensor headers support the diagram. Use **Next** to follow a token from its ID to vocabulary scores. Click an arrow or its legend key to see what it carries. The terminal text view uses `]` and `[` to step forward and back. A serving alias alone cannot identify physical layers. Quantized tensor dimensions describe packed storage.

## Inspect and compare

Use `harkness architecture list` for current gallery IDs. Run `harkness architecture inspect CHECKPOINT --base BASE` to see changed fields. Each argument can be a gallery ID or a local checkpoint directory. Bench exposes the same commands as `arb architecture`.

Save an interactive, single-file figure with `harkness architecture export CHECKPOINT --base BASE --output checkpoint.html`. The comparison is optional. Open the file in a browser to explore it offline. Workbench’s **Save interactive figure** exports the selected view and comparison. The walkthrough reports what each component receives and produces. Configuration and tensor rows establish the physical design. Only saved forward traces establish visit order on the measured inputs; the colors and output bars are illustrative.

For an agent using read-only MCP, discover `architecture_list` and `architecture_inspect` with `harkness mcp search architecture`. Get the IDs with `harkness mcp call harkness-architecture architecture_list`, then replace the sample IDs below with two values from that list. Omit `base` to inspect just one design.

```sh
harkness mcp call harkness-architecture architecture_inspect --args '{"id":"SELECTED_ID","base":"BASE_ID"}'
```

## Measure an architecture change

- To preview a tied-layer schedule, run `harkness architecture loop CHECKPOINT_DIRECTORY --repeat 3 5 --passes 2 --preview`. Both indices are inclusive. This CPU runner supports the Qwen2 text decoder. To measure it, replace `--preview` with `--name "Repeat layers 3–5"`. The runner measures the native, altered and restored paths.
- To train a small decoder, save the following as `recipe.json` and run `harkness architecture build recipe.json --name "Shared core"`. Here the model visits its middle MoE block twice. To test another schedule with the same trained weights, change `order` and pass `--weights PATH/receipt.safetensors` on the second build. Keep the physical blocks and their dimensions compatible.

```json
{"schema":"harkness.custom-decoder/v1","width":24,"heads":3,"experts":4,"top_k":2,"blocks":["attention","moe","ffn"],"order":[0,1,1,2]}
```

Use the returned gallery ID as CHECKPOINT in the export command above. Open the returned gallery ID to inspect measured visits and the experiment receipt. Configuration and tensor headers describe the stored design. A measured run establishes which layers executed on its inputs. To compare quality, score the native and changed designs on the same held-out examples.
