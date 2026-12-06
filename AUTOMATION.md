# Local development and release automation

The local release gate runs without API calls, downloads, paid services or publication:

```powershell
.\tools\release_candidate.ps1 -RequireGpu
```

The launcher locates the configured Blender executable or the existing Steam installation. It uses Blender's bundled Python, so no separate Python installation is needed. `-RequireGpu` requires a successful GPU render on a supported Cycles backend; omit it on machines where CPU fallback is acceptable.

Each run checks the automation regressions, all prototype tests and all extension tests, validates the manifest, builds a new ZIP, installs it in a disposable offline profile, restarts Blender, renders six images, exports all three formats, and checks registration and source preservation. The gate requires zero failures, errors and skips, and at least the established 32 prototype and 146 extension tests. It clears inherited test-bypass flags in child processes and refuses overlapping gate runs.

Evidence is written to a unique `tests/_output/release-gate/run-*/` directory. `result.json` records the source commit, working-tree state, content hashes, commands, logs, test counts, package checksum and installed smoke evidence. `tests/_output/release-gate/latest.json` records the latest attempt, including failure. A PASS is valid for the recorded source and ZIP only. An interrupted run may remain RUNNING; it must never be treated as PASS. Inspect the recorded process before removing a stale `running.lock`.

Only a successful run promotes the new ZIP and checksum to `dist/`. Prior dist artifacts are retained under the run's `previous-dist/` directory. Failed runs retain their logs and leave the previous release package in place. A source change during verification rejects the candidate. This workflow never commits, pushes, tags or publishes automatically.

## Agent development loop

1. Read the project instructions and inspect status. Preserve user changes before edits.
2. Take one bounded bug or review finding, reproduce it, make the smallest appropriate fix and run focused regression checks.
3. Run the complete gate after integration, inspect its evidence and update the project status. Keep meaningful local commits on `codex/` branches.
4. Stop at a verified local candidate. The user approves public pushes, tags and releases.

This is an on-demand local workflow, not a scheduled or continuously running paid agent. The assistant can execute it directly; the user does not need to relay commands.

## Anthropic promotional-credit constraint

Only existing promotional API credits are authorized. Before any model request, verify the actual linked organization/workspace, eligible product, remaining promotional balance, expiry, current spend limits, and that no purchased-credit, auto-reload or invoiced charges can occur. Use small tasks with an explicit budget and capture provider usage evidence; a CLI budget alone does not establish promotional eligibility or prevent all billing fallback.

As checked on 2026-12-06, Claude Code 2.1.332 reports an authenticated Claude Max subscription. No Anthropic API key, auth token or base URL is configured in process, user or machine environment variables. The promotional balance and limits were not verified: the available Windows browser could not be inspected because browser URL-policy enforcement was unsupported. No Claude model request was made by this takeover run. No secret values were read or printed.

Anthropic's [subscriber API-credit documentation](https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers) distinguishes covered API/Agent SDK usage from excluded Claude Code sessions. Eligibility must be checked against the actual grant. Do not infer a remaining balance from the subscription tier or old chat estimates, use subscription login as proof of API authorization, purchase credits, or enable auto-reload. Keep paid delegation blocked until the above evidence is available through a supported authenticated interface. Continue local engineering independently.
