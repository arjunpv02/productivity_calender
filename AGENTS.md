# Instructions for coding agents

Read these before changing anything, in this order:

1. [project-context/01-requirements.md](project-context/01-requirements.md): what the owner asked for
2. [project-context/02-architecture.md](project-context/02-architecture.md): how it is built
3. [project-context/03-progress.md](project-context/03-progress.md): what is done and pending
4. [project-context/04-development.md](project-context/04-development.md): branches, run, test

## Rules
- Work on `main`. Platform branches get only their own folder (see 04).
- `main` is production. Ask the owner before any push.
- Never commit secrets, user data, `node_modules` or `__pycache__`.
- Data stays on the device unless the user connects a server. Do not break this.
- Ask when unclear. One question at a time, with a recommendation.
- Answer in short, simple bullets. Say what was tested and what was not.
- After each change update `project-context/03-progress.md` and the affected READMEs.
