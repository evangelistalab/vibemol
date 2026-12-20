# Which orbitals change in excited water?

The [water RHF fixture](../../../tests/fixtures/results/v2/documents/forte2-water-analysis.vibemol.json) contains one ground state. This session first checks its contents, then opens a [separate two-state calculation](water-ci.vibemol.json) to answer the excited-state question. The [unsupported-version example](unsupported-version.vibemol.json) is the document inside the [invalid version fixture](../../../tests/fixtures/results/invalid/version.json).

The second calculation used the same water geometry and RHF/cc-pVDZ reference from [water_analysis](../../../tools/fixtures/make_results_v2_forte2.py). Forte2 2026.12.3 (local checkout `6458367d`) computed two singlet CI roots with four core orbitals and two electrons in two active orbitals. The export requested `spectra` and `configurations`. This small active space illustrates how to read a file. It is unsuitable for quantitative excitation energies.

## Agent answer

The supplied RHF water file has only the SCF ground state. It contains neither natural occupations nor configurations. In the separate two-state water CI calculation, S0 has active natural occupations 1.999772 and 0.000228. Its leading determinant is `20` (99.989%). S1 has occupations 1 and 1, with `ab` and `ba` at 50% each. The configuration rows identify MOs 5 and 6. Compared with the dominant S0 determinant, MO 5 loses one electron and MO 6 gains one. The [two-panel figure](analysis-10.png) shows both. The offline kit rejected the malformed document with `unsupported-version` at `$.version`.

![Active orbitals 5 and 6 of water](analysis-10.png)

## Recording

Codex, the AI agent, chose the tools and arguments interactively and wrote the final answer. A Python client script relayed those calls to the MCP server over stdio and recorded the replies.

The [complete transcript](analysis.json) contains the tool arguments, structured results and final answer. The client verified the JSON text against each structured result and saved the original PNG bytes. The Python MCP SDK connected over stdio to vibemol-mcp 0.11.0 with the repository as its allowed root. The locally served app still reported 0.10.35 before the release stamp.

### Private Chromium workspace

| Tool | Arguments | Outcome |
| --- | --- | --- |
| `app_info` | `{}` | OK |
| `local_open_files` | `{"paths":["tests/fixtures/results/v2/documents/forte2-water-analysis.vibemol.json"]}` | OK |
| `results_describe` | `{}` | OK |
| `results_summary` | `{"path":"tests/fixtures/results/v2/documents/forte2-water-analysis.vibemol.json"}` | OK |
| `local_open_files` | `{"paths":["docs/api/mcp-sessions/water-ci.vibemol.json"],"options":{"clearFirst":true}}` | OK |
| `results_describe` | `{}` | OK |
| `orbitals_list` | `{}` | OK |
| `orbitals_show` | `{"indices":[5,6]}` | OK |
| `figure_targets` | `{}` | OK |
| `figure_export` | `{"targets":[{"id":"cube-29","label":"MO 5"},{"id":"cube-30","label":"MO 6"}],"width":1100,"cols":2,"camera":"fit","background":"white","format":"png","labelPosition":"below","fontPt":12}` | [PNG](analysis-10.png) |

### Offline server

| Tool | Arguments | Outcome |
| --- | --- | --- |
| `results_check` | `{"path":"docs/api/mcp-sessions/unsupported-version.vibemol.json"}` | unsupported-version |
