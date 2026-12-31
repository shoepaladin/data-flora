# Notes for Claude Code

Read HANDOFF.md before changing anything.

- Wikipedia's classification is the source of truth. Never move or correct a group, even when another source disagrees. `data/check-these.csv` is only for finding our own matching mistakes.
- Decide closeness by nesting (depth of the shared group on one lineage), never by counting steps.
- On screen, a lineage shows only kingdom, phylum, class, order, family, genus and species, plus the shared group.
- The shared group is outlined in both colours. Do not list or suggest other close animals: the owner asked for only the relationship between the two picks.
- Do not open a pull request unless the owner asks. Show the owner a running demo before deploying.
- Never put a Claude session link in a commit, pull request or comment.
- After any change to `docs/` or `pipeline/5_build.py`, run `node tests/check.js 200`. It must report 0 wrong and 0 too wide.
