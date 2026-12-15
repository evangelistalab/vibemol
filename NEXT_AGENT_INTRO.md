# Start here — VibeMol handoff

Reviewed **2026-12-15** for the **0.10.31** runtime.

Read these files in order:

1. [AGENTS.md](AGENTS.md): current instructions first, followed by historical evidence. Historical requests to start a stage are not a current work order.
2. [VIBEMOL_CONTEXT.md](VIBEMOL_CONTEXT.md): shipped behavior, architecture, verification and paused work.
3. [Product roadmap](docs/roadmap.md): the selected 0.11 scope, delivered features and held work.

The latest runtime covered by this handoff is **0.10.31**. The
[release sections in AGENTS.md](AGENTS.md) hold the verified deployment evidence.

**0.11 is selected.** See [Current priority](docs/roadmap.md#current-priority).
The first task is Track A, the registry gaps, from a prompt Francesco supplies.
The command bus stays stopped, and the paused AI connector prototype stays
unmerged.

Francesco is the product owner and a computational chemist. Use plain language, concrete measurements and a recommendation. Diagnose before changing product code. Keep visual review iterative when requested. Do not ask again for work already authorized or expand a small repair into an architecture program.

The runtime uses **classic scripts in fixed order, with no bundler or ES modules**. Keep new units below 15 dependencies and audit construction order on extraction. Scientific source buffers have private ownership; use their copy boundaries.

The acceptance rule is **39 passing / 0 failing / 39**, with the accepted-failure set **intentionally empty**. Both video exporters and both Looks material-family paths must complete. Captures, checkpoint counts, cache identities, units, WebKit, construction, widget and compatibility jobs, and the 260-binding AST ratchet remain required. Preserve failures and report them; do not retry, change expectations or re-record captures without the relevant authorization.

Start by reading `git status`, the branch and recent history. Preserve unrelated local files. `docs/connector-pilot/`, `COMMANDS_AND_CONTROLS_PLAN.md` and the reference patch were local, untracked material at this handoff; do not assume another checkout contains them or add them incidentally. See the context file for preserved prototype branches.
