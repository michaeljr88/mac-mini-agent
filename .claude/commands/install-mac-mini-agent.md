---
model: opus
description: One-command installer for the full Mac Mini Agent stack — steer, drive, listen, direct, hooks, teams, gen UI
---

# Purpose

Run on any Mac to turn it into an AI agent sandbox. Installs Homebrew, prerequisites, clones the mac-mini-agent repo, builds steer (Swift), sets up Python environments (drive/listen/direct), configures the DeepSeek API key, and runs a full verification suite.

## Variables

LISTEN_PORT: 7600

## Codebase Structure

```
mac-mini-agent/
├── apps/
│   ├── steer/          # Swift CLI — needs swift build -c release
│   ├── drive/          # Python CLI — needs uv (tmux-based task runner)
│   ├── listen/         # Python — needs uv (FastAPI job server)
│   └── direct/         # Python — needs uv (HTTP client to listen)
├── .claude/
│   ├── commands/       # Slash commands
│   ├── skills/         # Agent skills (steer, drive)
│   └── agents/         # System prompts
├── hooks/              # Claude Code hooks
├── teams/              # Agent team orchestration
├── gen/                # UI generator
└── justfile            # Task runner recipes
```

## Manual Prerequisites

Before running this installer, the user **must** grant the following permissions manually through System Settings. These cannot be automated.

| Permission | Why | How |
|------------|-----|-----|
| **Accessibility** | Steer needs to click, type, and read UI elements | System Settings > Privacy & Security > Accessibility > add Terminal |
| **Screen Recording** | Steer needs to capture screenshots (`steer see`) | System Settings > Privacy & Security > Screen Recording > add Terminal |
| **Full Disk Access** | Required for `systemsetup` and broad file access | System Settings > Privacy & Security > Full Disk Access > add Terminal |

**Before starting the workflow**, ask the user: "Have you granted Accessibility, Screen Recording, and Full Disk Access to Terminal in System Settings? The verification checks will fail without these."

If the user says no or is unsure, show the table above and wait for confirmation before proceeding.

## Instructions

- All commands run locally via Bash — this runs ON the target Mac
- Run each command individually so you can check the output before proceeding
- If a dependency is already installed, skip it and note the version
- If a step fails, stop and report the failure — do not continue blindly
- Do NOT install Xcode.app — only Xcode Command Line Tools are needed
- Do NOT attempt to modify macOS permissions via CLI — they must be granted manually (see Manual Prerequisites above)
- Use `brew` for all package installations
- Use `uv` for all Python dependency management — do NOT use pip
- Build steer in release mode: `swift build -c release`
- Verify each tool works after installation by running its `--help` or `--version`
- The verification phase must test real functionality, not just that binaries exist
- Every verification check must produce a clear PASS or FAIL result

## Environment Variables

The user must have `DEEPSEEK_API_KEY` set in their shell environment before running this installer. This key is injected into the `.env` file at the end of the install phase.

If not set, ask the user to export it:
```bash
export DEEPSEEK_API_KEY="sk-or-v1-..."
```

## Workflow

### Phase 1: Install

1. Check macOS version:
   ```
   sw_vers
   ```

2. Check what's already installed — run `which` for each tool and capture versions:
   ```
   which brew swift tmux just uv git
   ```
   Then for each found tool, run its version command:
   - `brew --version`
   - `swift --version`
   - `tmux -V`
   - `just --version`
   - `uv --version`
   - `git --version`

3. Install Xcode Command Line Tools if Swift is missing:
   ```
   xcode-select --install
   ```
   If already installed, skip.

4. Install Homebrew if missing:
   ```
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```
   After installing, ensure Homebrew is on PATH (Apple Silicon path):
   ```
   export PATH="/opt/homebrew/bin:$PATH"
   ```
   If already installed, skip.

5. Install missing packages via Homebrew — only install what's missing:
   ```
   brew install just uv tmux
   ```

6. Clone the mac-mini-agent repo if not already present:
   ```
   git clone https://github.com/michaeljr88/mac-mini-agent.git
   ```
   If already cloned, `cd` into the directory and pull latest:
   ```
   cd mac-mini-agent && git pull
   ```

7. Build steer (Swift CLI):
   ```
   cd apps/steer && swift build -c release 2>&1 | tail -5
   ```
   Then symlink steer to a global PATH location:
   ```
   sudo ln -sf "$(pwd)/.build/release/steer" /opt/homebrew/bin/steer
   ```
   Verify the symlink works:
   ```
   which steer && steer --version
   ```

8. Install Python apps (drive, listen, direct) — `uv sync` will auto-create virtualenvs and install dependencies:
   ```
   cd apps/drive && uv sync
   cd apps/listen && uv sync
   cd apps/direct && uv sync
   ```
   If a `uv.lock` is missing or `uv sync` fails, fall back to `uv pip install -r requirements.txt` if a `requirements.txt` exists.

9. Copy `.env.sample` to `.env` and inject the DeepSeek API key:
   ```
   cd mac-mini-agent && cp -n .env.sample .env 2>/dev/null; true
   ```
   Then inject the API key from environment:
   ```
   sed -i '' "s|DEEPSEEK_API_KEY=.*|DEEPSEEK_API_KEY=$DEEPSEEK_API_KEY|" .env
   ```
   If `DEEPSEEK_API_KEY` is not set in the environment, ask the user to export it first, then re-run this step.

### Phase 2: Verify

Run each check and record PASS/FAIL. Do not stop on failure — run all checks and report results at the end.

10. **Steer binary** — confirm it runs and prints version:
    ```
    steer --version
    ```
    PASS if a version string is returned. FAIL if command not found.

11. **Steer screenshots** — take a screenshot of the desktop (tests Screen Recording permission):
    ```
    steer see --json
    ```
    PASS if JSON output contains a `screenshot` path to a valid PNG. FAIL if error or permission denied.

12. **Steer OCR** — run OCR on whatever is on screen (tests Vision framework):
    ```
    steer ocr --json
    ```
    PASS if JSON output contains `elements` array. FAIL if error.

13. **Steer apps** — list running applications (tests Accessibility):
    ```
    steer apps --json
    ```
    PASS if JSON output is an array with at least one app. FAIL if empty or error.

14. **Drive --help** — verify the drive CLI parses correctly:
    ```
    cd apps/drive && uv run python main.py --help
    ```
    PASS if help text shows session and run commands. FAIL if error.

15. **Drive session** — create and destroy a tmux session (tests tmux integration):
    ```
    cd apps/drive && uv run python main.py session create --name verify-test --json
    cd apps/drive && uv run python main.py session list --json
    cd apps/drive && uv run python main.py session kill verify-test --json
    ```
    PASS if session creates, appears in list, and kills cleanly. FAIL if any step errors.

16. **Drive run** — execute a command in a tmux session (tests sentinel protocol):
    ```
    cd apps/drive && uv run python main.py session create --name verify-run --json
    cd apps/drive && uv run python main.py run verify-run "echo hello-from-mac-mini-agent" --json
    cd apps/drive && uv run python main.py session kill verify-run --json
    ```
    PASS if run output contains "hello-from-mac-mini-agent" and exit code 0. FAIL otherwise.

17. **Listen server** — start listen, verify it responds on port 7600, then stop it:
    ```
    cd apps/listen && uv run python main.py &
    LISTEN_PID=$!
    sleep 3
    curl -s http://localhost:7600/jobs
    kill $LISTEN_PID 2>/dev/null
    wait $LISTEN_PID 2>/dev/null
    ```
    PASS if curl returns a response (YAML or JSON). FAIL if connection refused or error.

18. **Direct client** — verify the CLI sends a ping to listen:
    ```
    cd apps/direct && uv run python main.py --help
    ```
    PASS if help text shows start/get/list/stop commands. FAIL if error.

19. **Justfile** — verify all recipes are visible:
    ```
    just --list
    ```
    PASS if output includes listen, send, job, jobs, stop, or similar recipes. FAIL if `just` command not found or no recipes listed.

20. **Env file** — verify the `.env` file exists and contains the DeepSeek API key:
    ```
    grep -q "DEEPSEEK_API_KEY=sk-or" .env && echo "PASS: DeepSeek API key configured" || echo "FAIL: DeepSeek API key not found in .env"
    ```

21. Remind the user about manual macOS permissions if any steer checks failed:

    | Permission | Why | How |
    |------------|-----|-----|
    | **Accessibility** | steer click, type, hotkey, drag, apps | System Settings > Privacy & Security > Accessibility > add Terminal |
    | **Screen Recording** | steer see, ocr | System Settings > Privacy & Security > Screen Recording > add Terminal |
    | **Full Disk Access** | systemsetup, broad file access | System Settings > Privacy & Security > Full Disk Access > add Terminal |

22. Now follow the `Report` section to report the completed work.

## Report

Present results in this format:

## Mac Mini Agent: [hostname]

**macOS**: [version]
**Repo**: [path]

### Dependencies

| Tool | Status | Version |
|------|--------|---------|
| Xcode CLI Tools | [installed/missing] | [version] |
| Homebrew | [installed/missing] | [version] |
| Swift | [installed/missing] | [version] |
| tmux | [installed/missing] | [version] |
| just | [installed/missing] | [version] |
| uv | [installed/missing] | [version] |
| git | [installed/missing] | [version] |

### Apps

| App | Build | Notes |
|-----|-------|-------|
| steer | [built/failed] | [binary path or error] |
| drive | [ready/failed] | [version or error] |
| listen | [ready/failed] | [notes] |
| direct | [ready/failed] | [notes] |

### Verification

| Check | Result | Details |
|-------|--------|---------|
| steer --version | [PASS/FAIL] | [version or error] |
| steer see (screenshot) | [PASS/FAIL] | [screenshot path or error] |
| steer ocr | [PASS/FAIL] | [element count or error] |
| steer apps | [PASS/FAIL] | [app count or error] |
| drive --help | [PASS/FAIL] | [commands found or error] |
| drive session create/kill | [PASS/FAIL] | [details] |
| drive run (sentinel) | [PASS/FAIL] | [output or error] |
| listen server | [PASS/FAIL] | [response or error] |
| direct --help | [PASS/FAIL] | [commands found or error] |
| just --list | [PASS/FAIL] | [recipe count or error] |
| .env file (API key) | [PASS/FAIL] | [status] |

### Permissions

If any steer checks failed, list which permissions need to be granted:

| Permission | How |
|------------|-----|
| Accessibility | System Settings > Privacy & Security > Accessibility > add Terminal |
| Screen Recording | System Settings > Privacy & Security > Screen Recording > add Terminal |
| Full Disk Access | System Settings > Privacy & Security > Full Disk Access > add Terminal |

### Result

**[X/11 checks passed]** — [READY / NOT READY — needs attention]

If all 11 pass: "Mac Mini Agent is fully operational. Start the server with `just listen`."
If any fail: List what needs to be fixed before the agent is operational.

### Fix It?

If any dependencies are missing or any checks failed (excluding macOS permissions which require manual setup), ask the user:

> "Would you like me to install the missing pieces and re-run the failed checks?"

If they say yes, go back and install/fix only what failed, then re-run only the failed verification checks and present an updated report.
