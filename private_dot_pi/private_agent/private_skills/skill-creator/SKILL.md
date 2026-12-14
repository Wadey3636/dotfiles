---
name: skill-creator
description: Create, refine, or review Pi skills and their supporting scripts, references, and assets. Use when the user wants a new skill or changes to an existing skill's instructions, scope, or discovery behavior.
---

# Skill Creator

Create skills that give another Pi session useful, non-obvious guidance. Adapt the work to the request: a small update needs a focused edit, not a full design process.

## Choose scope before writing

For every new skill, ask the user whether it should be **global** or **for a specific project** before creating files. If the user already explicitly supplied the scope or destination in the current request, honor it without asking again. Do not infer scope from the current working directory or from where this creator skill is installed.

Use `ask_user_question` when available, otherwise ask in plain text:

> Should this skill be available globally, or only for a specific project?
>
> - Global — available across projects.
> - Specific project — stored with that project; ask for its path if not already known.

Resolve the destination:

| Scope | Default skill directory |
| --- | --- |
| Global | `~/.pi/agent/skills/<skill-name>/` |
| Project | `<project-root>/.pi/skills/<skill-name>/` |

Respect an explicitly configured Pi agent directory instead of assuming `~/.pi/agent`. Pi also supports `~/.agents/skills/` and project `.agents/skills/`; preserve those locations when the user selects them or when updating an existing skill. Do not install duplicate copies into multiple discovery roots.

For project scope, confirm the intended project root when it is ambiguous. Do not use this creator's directory as the target project. Present the resolved destination before writing; no extra approval round is needed once the user has chosen the scope and the destination is clear.

For updates, inspect and preserve the existing skill's location. Ask which copy to edit if multiple candidates exist. Do not move a skill between scopes without an explicit request. Inspect the destination before writing; never silently replace an unrelated skill with the same name. Pi reports name collisions and keeps the first discovered copy, so do not rely on a project copy overriding a global copy.

## Understand the capability

Use the user's request and relevant local artifacts to determine:

- What requests should activate the skill, and what successful output looks like.
- Which non-obvious procedures, constraints, conventions, or domain facts change the agent's decisions.
- Which tools and dependencies actually exist in the target environment.

Ask only for missing information that affects the result. Request concrete examples when the task boundary is unclear, not as a mandatory questionnaire. A skill is for reusable task guidance; do not turn a one-off instruction into a sprawling framework.

When adapting a skill from Codex or another host, preserve useful reasoning and workflows, but translate paths, invocation commands, tools, and metadata to Pi. Do not copy host-specific UI metadata, initializers, validators, or unavailable tool assumptions merely because the source contains them.

## Keep instructions lean and scoped

Assume the agent is already capable. Include only guidance that improves its decisions; omit generic advice and repeated system rules.

- Preserve user intent, chosen products, scope, and authorization boundaries. A skill does not grant permission for delegation, external mutations, or unrelated configuration changes.
- Match specificity to risk. Describe outcomes and decision criteria for open-ended work; use fixed sequences or scripts where deviation causes a concrete correctness or safety problem.
- Distinguish actual requirements from examples and preferences. Do not universalize one past failure.
- Keep discovery precise. Put what the skill does and when to use it in the description, not a catchall list of capabilities.
- Keep the entrypoint short. Move substantial conditional detail into linked references, and load only the relevant references.
- Never embed credentials or secrets. Do not copy private project details into a global skill without the user's intent to make them reusable across projects.

## Write the skill

Use a directory named after the skill containing `SKILL.md`. Choose a short, action-oriented name of at most 64 characters using lowercase letters, digits, and single hyphens; no leading, trailing, or consecutive hyphens.

Start with YAML frontmatter containing `name` and a nonempty `description` of at most 1024 characters. Match the name to the directory for portability. Quote descriptions when YAML punctuation would otherwise make them invalid.

```markdown
---
name: example-workflow
description: Perform the specific workflow. Use when the user requests the corresponding task or deliverable.
---

# Example Workflow

State the desired outcome, relevant decision criteria, and non-obvious constraints.
Describe the workflow at the level of detail its correctness requires.
```

Replace the example with task-specific instructions; leave no placeholders. Keep automatic model discovery enabled by default. Only add `disable-model-invocation: true` when the user explicitly wants command-only invocation. Pi uses `/skill:<name>`; do not substitute Codex's `$skill-name` syntax or `agents/openai.yaml` invocation policy.

Add resources only when they have concrete value:

- `scripts/`: deterministic or repeated operations. Document inputs, dependencies, effects, and failure handling as needed; run new or changed scripts safely to check them.
- `references/`: schemas, domain rules, detailed procedures, or mode-specific guidance. Link each reference from the entrypoint or another reachable reference, stating when to read it.
- `assets/`: templates or files used in generated output rather than instructions.

Resolve bundled relative paths against the skill directory, not the working directory. Keep the skill self-contained where practical; link to authoritative documentation instead of copying large manuals. Do not create empty directories, unnecessary READMEs, changelogs, or unused examples. For a simple skill, `SKILL.md` alone is enough.

For updates, read existing instructions and supporting resources before editing. Preserve useful customizations and supported metadata. Inspect references and callers before removing resources.

## Validate and finish

Check the completed artifact, not just the plan:

1. Parse or otherwise verify the YAML frontmatter, name rules, description length, and matching directory name. If Pi's installed loader is readily available, use it to check discovery and diagnostics; do not assume a Codex validator is installed.
2. Check that linked local files exist, paths resolve from the skill directory, instructions have no unfinished scaffolding, and required tools or dependencies are documented accurately.
3. Walk through representative requests, including a nearby request that should not activate the skill. Check that the description routes appropriately and the workflow preserves scope and permissions.
4. For this creator's scope workflow, check new-global, new-project, explicit-destination, and existing-skill-update cases: missing scope must trigger a question; an explicit scope must not be asked again; updates must not silently move files.
5. Test executable helpers with safe representative inputs, preferably in a temporary workspace. Distinguish actual execution from a reasoning-only walkthrough. Independent subagent testing is optional and requires authorization; skill creation alone does not authorize delegation.

Fix demonstrated issues rather than accumulating speculative rules. Report the final path, what was created or changed, and which checks actually ran. Tell the user to run `/reload` to refresh skills in an active Pi session, then invoke `/skill:<name>` if desired. Do not change settings or package the skill unless requested.
