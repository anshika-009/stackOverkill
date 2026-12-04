# Harbourline: Bug Hunt

Harbourline sells boating supplies online. The platform has problems. Your team has to find
them, fix them and explain them.

**All four stages are open from the start.** Work in any order.

## Contents
- [Quick start](#quick-start)
- [What you are expected to do](#what-you-are-expected-to-do)
- [The four stages](#the-four-stages)
- [How to work on a bug](#how-to-work-on-a-bug)
- [How you are judged](#how-you-are-judged)
- [Rules](#rules)
- [Using AI](#using-ai)
- [Final submission](#final-submission)

## Quick start
You need Python 3.10 or newer. There is nothing to install.

Unzip the project, open a terminal **in the `harbourline` folder** and run:

```bash
python run_tests.py        # all stages
python run_tests.py 2      # one stage
```

If `python` does not work, try `python3` (macOS and Linux) or `py` (Windows). **Some tests
fail at the start. That is expected.**

Before you change anything, keep a copy of the original project so you can compare later.

## What you are expected to do
For each bug you find:

1. **Reproduce it.** Show that it happens, with a small test or script.
2. **Find the cause.** Know why it happens, not only where.
3. **Fix it** in `harbor/`, following the rules in `docs/`.
4. **Check your fix.** Think about what else could still break it.
5. **Explain it** in your report.

We don't tell you how many bugs there are.

| Path | What it is | May you change it? |
|---|---|---|
| `tickets/` | What people reported | No |
| `docs/` | The business rules. **They decide what is correct** | No |
| `harbor/` | The code | **Yes. Your fixes go here** |
| `data/` | Sample prices and stock events | No |
| `tests/` | Basic tests | You may add your own |
| `REPORT_TEMPLATE.md` | The form for your report | Copy it to `REPORT.md` |
| `AGENTS.md`, `CLAUDE.md`, `.claude/` | The AI mentor rules | No |

These three files stand in for outside systems and are not yours to fix:
`harbor/dispatch/gateway.py`, `harbor/dispatch/warehouse.py` and
`harbor/returns/provider.py`. Grading uses its own copies.

## The four stages
| Stage | Area | Start with | Rules | Share of code score |
|---|---|---|---|---|
| 1 | Checkout: prices, discounts, tax | `tickets/stage1.md` | `docs/stage1_rules.md` | 15% |
| 2 | Inventory: stock events and holds | `tickets/stage2.md` | `docs/stage2_rules.md` | 20% |
| 3 | Dispatch: placing orders | `tickets/stage3.md` | `docs/stage3_rules.md` | 30% |
| 4 | Returns: refunds and restocking | `tickets/stage4.md` | `docs/stage4_rules.md` | 35% |

Later stages are harder. They also use code from earlier stages, so a failure in a later stage
can start in an earlier one. If you are new to this kind of work, begin with stage 1.

## How to work on a bug
- **Read the rules first.** Read the whole rules file for a stage, not just the part a ticket
  seems to be about.
- **Tickets are clues.** They describe what people noticed. One ticket may have more than one
  cause, and **not every problem has a ticket**.
- **Passing the basic tests does not mean your code is correct.** The organizers use many
  more tests, which you will not see. They are based only on the rules in `docs/`.
- **Write your own tests.** Try repeated, empty, boundary, interrupted and simultaneous cases.
- **Odd is not always wrong.** If code follows the rules, it is right, even if it looks
  strange. Changing it can lose you marks.
- **Check for side effects.** After each fix, run the tests again.

## How you are judged
| Part | What we look at |
|---|---|
| **Code** | Hidden tests, run on your final submission. Each bug you fully fix earns points; harder bugs earn more |
| **Report** | Whether you reproduced each bug, understood its cause and can defend your fix |
| **Interview** | You explain your changes, and may be asked to make a small change, without AI |

The organizers will tell you how much each part counts.

A half fix may not score. A fix that solves one problem but breaks another rule may score
nothing for either. You do not need to finish everything: submit what you have.

## Rules
- You must be able to explain every change you submit.
- Fix the cause. Code written to satisfy particular test inputs scores nothing.
- Keep existing class names, method names and signatures. You may add helpers inside `harbor/`.
- Use only the Python standard library.
- Grading takes only the `.py` files in `harbor/`. It ignores your tests and other files.
- Do not share code or answers with other teams.
- Do not try to get the organizers' tests or answers.

## Using AI
You may use AI to **learn how to solve** a problem. You may not use it to solve the problem.
This applies to every AI tool, including chat websites and editor autocomplete.

| Allowed | Not allowed |
|---|---|
| Explaining Python or a general idea | Having AI write or edit any fix |
| Help reading an error | Pasting code into AI to ask what is wrong and how to fix it |
| Questions and hints about one problem | Asking AI to find or list the bugs |
| Help planning your own experiment | Having AI write your report |

This project includes mentor instructions that many coding agents load by themselves
(`AGENTS.md`; Claude Code also loads `CLAUDE.md` and the `debug-mentor` skill). Open your
agent **in the `harbourline` folder**. For another tool, first ask it to read `AGENTS.md` and
follow it.

A good way to ask: *"I am working on ticket HL-___. I expected ___, but I saw ___. I tried
___. Can you give me a hint?"*

- Do not change, delete or get around the mentor files. Organizers check them.
- Keep your AI chat history. You must submit it.
- Autocomplete does not follow the mentor rules, so turn it off for this competition.
- If a tool gives you a solution anyway, do not use it. Say so in your report.

## Final submission
Send **one zip file per team** before the deadline. The organizers will tell you the deadline
and where to send it.

### 1. Write your report
Copy `REPORT_TEMPLATE.md` to `REPORT.md` in the `harbourline` folder. Fill in the team
details, then one block for **each bug you fixed**. Write it in your own words. Write notes as
you go: it is much harder to remember afterwards.

If you understood a bug but could not fix it, include it and mark it "not fixed".

### 2. Add your AI chat history
Make a folder called `ai-chats` in the `harbourline` folder. Put your exported chats,
copied text or screenshots in it, from every team member and every tool. Remove passwords,
keys and unrelated personal information first. If your team used no AI, say so in
`REPORT.md`; you do not need the folder.

### 3. Run a last check
```bash
python run_tests.py
```

Then check this list:

- [ ] All your code changes are saved in the `harbor/` folder of this project.
- [ ] There is only one copy of the project inside the zip (remove backup copies).
- [ ] Debug prints and temporary changes are removed.
- [ ] `REPORT.md` is complete.
- [ ] `ai-chats/` is included, or the report says no AI was used.
- [ ] The mentor files are still there and unchanged.
- [ ] Every team member can explain every change.

### 4. Make the zip
The zip should look like this:

```
team-YourTeamName.zip
└── harbourline/
    ├── REPORT.md
    ├── ai-chats/
    ├── harbor/          your fixed code
    ├── tests/           including any tests you wrote
    ├── AGENTS.md, CLAUDE.md, .claude/
    └── ...              all other project files
```

Zip the **whole `harbourline` folder**. Run one of these from the folder that **contains**
`harbourline`, replacing `YourTeamName`. The `.claude` folder is hidden on some systems, but
it must be in the zip.

macOS or Linux:
```bash
zip -r team-YourTeamName.zip harbourline -x "*/__pycache__/*" "*.DS_Store"
```

Windows PowerShell:
```powershell
Compress-Archive -Path harbourline -DestinationPath team-YourTeamName.zip
```

### 5. Check the zip
Unzip it into a new, empty folder. Check that `.claude`, `harbor`, `REPORT.md` and your
`ai-chats` folder (if you used AI) are there. Open a terminal in the unzipped `harbourline` folder and
run `python run_tests.py`. The results should match your last check. Then send that zip. Do not send a link to files you might still change.

Good luck.
