---
name: work-map
description: Use when the user wants to see, review or show others what a coding assistant (or a team) built on a branch, a commit range, a release or across handoff docs, as a visual page rather than a git log. Triggers: "show what we did", "visual summary of this branch", "review the work on <branch>", "map of the phases", "what did the assistant build", "report for the owner/manager", "changelog page", "explain this branch to a non-engineer".
---

# work-map

One white HTML page that shows, by area and date, what was built, what was fixed, what is live, and what needs the reader's attention. The reader may not be an engineer. Every fact on the page traces to git, a handoff doc, or a command run this session.

`<skill-dir>` = the folder containing this SKILL.md.

## Language level

Ask nothing; take it from the request, default `plain`.

| Level | Reader | Words |
|---|---|---|
| `plain` (default) | owner, manager, client | What a person can now do or no longer suffers. No code names, file paths, commit ids, or tool names. Numbers kept. |
| `mixed` | product people, tech-curious | Plain sentences; a needed term stays, with its meaning in brackets the first time. |
| `technical` | engineers | Engineer wording; function names, migrations, commit ids allowed. |

`plain` and `mixed` may also carry a technical twin: write any text field as `{"plain": "...", "technical": "..."}` and the page shows a Plain / Technical switch. Do this when the user asks for both, or says engineers will read it too.

## Steps

1. **Scope.** Find the range: the branch against its base (`git merge-base <base> <branch>`), a given range, or "everything in the handoffs" (read `handoff*.md` history oldest first). Base unclear and no upstream? Use the default branch and say so on the page.
2. **Facts, by command.** `git log --reverse --format='%h %ad %s' --date=short <base>..<head>`, `git rev-list --count`, merges (`--merges`), docs commits (spec/plan), plus handoff "What changed", "Verified", deploy and test lines. Ledgers and review reports give decisions and deferred items. Note where each fact came from.
3. **Phases.** Cut the history into 3 to 30 phases. A new phase starts at a spec or plan commit, a merged feature branch, a new conventional-commit scope, or a gap of a day or more. Fix commits that follow a feature belong to that feature's phase. Each phase goes in one **lane**: a part of the product a reader recognises (e.g. "Screens", "Documents", "Security", "Billing"), 2 to 7 lanes. A lane is never a stage of work ("Review", "Fixes", "Cleanup"): a review's fixes go in the phase and lane of what they fixed. `deps` links a phase to the earlier phase it builds on, in another lane.
4. **Write each phase** (the data contract is below):
   - `title`: what someone can now do, not the commit subject.
   - `what`: one sentence of the outcome for a person.
   - `built`: up to 5 items. `fixed`: up to 4, each saying what went wrong for a person, not the code cause.
   - `proof`: the check and its result, copied from a command or doc ("212 tests passed", "deployed as v1.4, health check 200"). Nothing checked? Write "Not checked."
   - `status`: `live` only with deploy evidence; `built` = done, not live; `wip`; `dropped` (reverted or abandoned).
   - `ref`: commit range, shown only in the technical view.
5. **Attention.** `decisions` = calls the assistant made on the user's behalf (ledger rulings, "my call" lines); `deferred` = known gaps left for later; `risks` = what could hurt if shipped as is, including anything unverified. Leave a group out rather than pad it.
6. **Figures.** 2 to 4, each from a command: saved changes (commits), phases, test count, live releases.
7. **Build.** Write `work-map.json`, then `python3 <skill-dir>/build.py work-map.json <out>.html`. Fix every `error:` line. Fix every `lint:` line by rewording; keep a term only at `mixed`/`technical` level.
8. **Look once.** If a browser tool exists, open the page, check the graph and one card at 1280px and 400px wide. Then deliver: publish it as a page if the host can, otherwise give the file path. Reply with the path or link and 3 lines: phases, what's live, the top attention item.

Save to `docs/work-map/<slug>.html` in the repo only if the user wants it kept; otherwise a scratch folder.

## Data contract

```json
{
  "title": "Agent rooms, part 1: who can join and what they see",
  "summary": "Admins can now set up team rooms of people and agents. Nothing is live yet; talking in rooms comes next.",
  "language": "plain",
  "figures": [{"value": "20", "label": "saved changes"}, {"value": "10,975", "label": "tests passing"}],
  "lanes": [{"key": "data", "name": "Data and rules"}, {"key": "screens", "name": "Screens"}],
  "phases": [{
    "id": "rules", "lane": "data", "date": "2026-12-02", "status": "built",
    "title": "Rooms decide what their members can see",
    "what": "Adding someone to a room gives them the room's access, and the admin sees exactly what they gain before confirming.",
    "built": ["A warning that lists what the person will newly see"],
    "fixed": ["A changed filter could widen someone's access without a warning"],
    "proof": "Review passed after 3 fix rounds; 34 tests cover it.",
    "ref": "331b284c..6e80b353", "deps": []
  }],
  "attention": {"decisions": ["A Viewer can only watch a room, never post"], "deferred": [], "risks": []},
  "next": [{"title": "Live room view", "text": "Messages appear as they happen."}],
  "sources": "From git log of feature/x and handoff.md (2 Dec)."
}
```

Any text field may be `{"plain": "...", "technical": "..."}`.

## The page (fixed by template.html; do not restyle)

White background, black ink, greys only, light only. Top: title, summary, figures. Then the lane graph (dates across, one stop per phase; solid = live, hollow = built, dashed = in progress), "Worth your attention", phase cards with an area filter, "What comes next", sources. Stops sit in phase order, so list phases oldest first; a rule marks where each day starts (each week, past 10 distinct dates).

## Common mistakes

| Mistake | Instead |
|---|---|
| Phase title is a commit subject ("feat(rooms): gain token") | What a person can now do |
| A fix described by its cause ("race in seat insert") | What went wrong for a person ("two admins adding the same person at once could break it") |
| `live` because the work is merged | `live` needs deploy evidence |
| A number typed from memory | Copy it from command output or the doc that states it |
| A lane called "Review" or "Fixes" | Lanes are product areas; fixes join the phase they fixed |
| Every commit becomes a phase | Group: a phase is a feature and its fixes |
| Attention section padded to look thorough | Real decisions, gaps and risks only, or leave the group out |
