# autoaprv

Automatically presses GitHub Copilot approval buttons such as **Allow Once**, **Allow All**, **Allow** and **Allow and Review Once** in every open VS Code window on Windows.

It uses Windows UI Automation (the accessibility API screen readers use), so it finds the real buttons by name and presses them directly. No screenshots, no OCR, no mouse movement. It works even when the VS Code window is in the background.

> **Warning:** Auto-approving lets the agent run terminal commands, edit files and call tools without your review. VS Code has built-in alternatives you should consider first: the **Allow all** permission level in the chat permissions picker, `chat.tools.terminal.autoApprove` rules, or `chat.tools.global.autoApprove`. See [Manage approvals and permissions](https://code.visualstudio.com/docs/agents/run/approvals).

## Requirements

- Windows
- Python 3.9+
- VS Code (stable or Insiders)

## Installation

### Option A: global command (recommended)

```powershell
git clone https://github.com/cumulophib/autoaprv.git
cd autoaprv
python -m pip install -e .
```

This installs the `autoclick` command, which works from any folder.

### Option B: virtual environment

```powershell
git clone https://github.com/cumulophib/autoaprv.git
cd autoaprv
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Usage

Start it in a separate PowerShell window and leave it running.

Global command (Option A):

```powershell
autoclick "Allow Once" "Allow All" "Allow" "Allow and Review Once"
```

Virtual environment (Option B), run from the project folder:

```powershell
.\.venv\Scripts\python.exe autoclick.py "Allow Once" "Allow All" "Allow" "Allow and Review Once"
```

Each argument is a button label to press:

- **Priority:** if several matching buttons are visible at once, the first label in the list wins.
- **Matching:** labels are case-insensitive. Keyboard hints like `(Ctrl+Enter)` in the button name are ignored.
- **Default:** without arguments, it uses `"Allow and Review Once" "Allow" "Allow All" "Allow Once"`.

Press **Ctrl+C** to stop.

### Options

| Option           | Description                                                |
| ---------------- | ---------------------------------------------------------- |
| `--dry-run`      | Only print which button would be pressed, don't press it.  |
| `--debug`        | Print the button names it sees that look like your labels. |
| `--interval 0.5` | Seconds between scans (default 1).                         |
| `--cooldown 2`   | Seconds to wait after a press (default 1).                 |

## How it works

1. Finds all top-level windows that belong to `Code.exe` / `Code - Insiders.exe`.
2. Asks UI Automation for all buttons in those windows.
3. Compares each button name with your labels and invokes the first match.
