# AI Disclosure

**Tool used:** Claude (Anthropic).

**What was AI-generated:** the first draft of all the modules in `src/budget_manager/`, the
tests in `tests/test_budget.py`, the sample CSV and the first drafts of README.md and DESIGN.md.
The CLI follows the argparse subcommand structure of the class example `cli.py`.

**Why:** to get a working, layered Release 1 quickly within the sprint, and then spend the time
understanding, testing and questioning the design choices (validation policy, atomic saves, undo).

**What I checked / changed myself:**
- [ ] Ran all tests and the CLI examples from the README myself
- [ ] Can explain each module and why validation sits at the boundaries
- [ ] _Add anything you changed, e.g. categories, currencies, messages_
