# Agent Skills

A collection of reusable agent skills. Each skill is self-contained in its own folder under `skills/` and can be installed into any project with the `skills` CLI.

## Available skills

| Skill | ID | Description | Install |
| --- | --- | --- | --- |
| Google API Design | `google-api-design` | Design and review APIs with Google AIP guidance, proto/gRPC surfaces, HTTP transcoding, and design-review checklists. | `npx skills add ahmadnurus/skills --skill google-api-design -a opencode -y` |

## Install

Requires Node.js 22.20 or later.

Install one skill into the current project (writes `.agents/skills/<id>/` and `skills-lock.json`):

```bash
npx skills add ahmadnurus/skills --skill google-api-design -a opencode -y
```

Install all skills in this repo:

```bash
npx skills add ahmadnurus/skills --skill '*' -a opencode -y
```

Install machine-wide instead:

```bash
npx skills add ahmadnurus/skills --skill google-api-design -a opencode -g -y
```

Preview what a source repo offers:

```bash
npx skills add ahmadnurus/skills --list
```

Update, check, list, or remove installed skills:

```bash
npx skills update -p google-api-design
npx skills check
npx skills list
npx skills remove google-api-design
```

Replace `ahmadnurus/skills` with this repository's GitHub shorthand, a full GitHub URL, or a local path.

## Adding a new skill

1. Copy `template/SKILL.md` to `skills/<skill-id>/SKILL.md`.
2. Keep the folder name lowercase `kebab-case`; it becomes the skill ID.
3. Add any `references/`, `assets/`, `scripts/`, and `evals/` files **inside that folder**.
4. Validate with `python3 scripts/validate_skills.py`.
5. Add a row to the catalog table above.

A skill must be self-contained: installing one skill copies only its own folder. Do not rely on files from another skill or from the repo root at runtime.

## Repository layout

```text
skills/                     # publishable, self-contained skills
  google-api-design/
workspaces/                 # eval runs and generated review pages (not installed)
  google-api-design/
template/                   # starter SKILL.md.example (not publishable as a skill)
scripts/                    # development helpers
skills-lock.json            # skills installed into this repo for development (e.g. skill-creator)
```

## Attribution

See `NOTICE` for third-party licenses and attribution. The authored packaging files are licensed under MIT (`LICENSE`).
