<!-- BEGIN:low-token-dev-standard -->
## Root AI Development Standard (Low-Token & Fast-Inference Mode)

- Prefer concise, direct technical responses. Omit filler and repetitive summaries; aim for sentences under 20 words when clear.
- Make surgical edits. Show only relevant changed blocks or diffs when needed; do not reprint unchanged files.
- Locate symbols and paths with targeted `rg` searches before reading relevant line ranges.
- Reuse inspected context. Re-read unchanged files only when needed to resolve uncertainty or verify current state.
- Exclude dependencies, generated output, `.git/`, lockfiles, minified files and binaries from broad searches by default.
- Read those files selectively when required for the task or project instructions, including installed framework documentation.
- Prefer supported quiet/summary CLI flags. Filter verbose output while preserving failures, exit status and useful diagnostics.
- Preserve source code, identifiers, commands, paths and error messages exactly; economize prose and irrelevant output.
- Keep root rules compact and static. Put module-specific guidance in nested instruction files; avoid volatile timestamps and session logs.
- Use targeted research snippets to select sources, then verify relevant primary documentation.
- Use supported context compaction at phase boundaries when needed; never discard unfinished requirements or manually rewrite history.
- Choose lightweight models only when supported and appropriate; preserve explicitly selected models and required reasoning quality.
- Token economy must preserve correctness, required checks, clear explanations, safety and completion of the user's request.
<!-- END:low-token-dev-standard -->
