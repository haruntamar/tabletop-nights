# AI usage reporting

Every member reports the AI tools he used for this project, so the work is transparent. Using many tokens is
not a failure, and using few is not a success.

## 1. Keep your logs (once)

Claude Code deletes local logs after 30 days by default. Set retention to 365 days (Windows PowerShell):

```powershell
$dir = Join-Path $HOME ".claude"; $file = Join-Path $dir "settings.json"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$raw = if (Test-Path $file) { Get-Content $file -Raw -Encoding UTF8 } else { "" }
$s = if ([string]::IsNullOrWhiteSpace($raw)) { [pscustomobject]@{} } else { $raw | ConvertFrom-Json }
$s | Add-Member -NotePropertyName cleanupPeriodDays -NotePropertyValue 365 -Force
[IO.File]::WriteAllText($file, ($s | ConvertTo-Json -Depth 20), (New-Object System.Text.UTF8Encoding $false))
```

Other tools: set the longest log retention they offer.

## 2. Measure

- Local logs: [ccusage](https://ccusage.com/) or [Tokscale](https://github.com/junhoyeo/tokscale) read Claude Code,
  Codex and other agents' logs.
- Chat tools that keep usage only online (claude.ai, ChatGPT, Gemini): use the usage page of your account, or
  describe the use in the notes column when no number is available.
- Start agents from inside this repository folder, so this project's sessions are easy to separate.

## 3. Report every week

Add one row per tool to your own file in `docs/ai-usage/` (`harun.md`, `osman.md`, `muhammet.md`, `ahmet.md`,
`efe.md`). One file per person avoids merge conflicts.

## 4. In commits and pull requests

- Commits carry no AI author lines; the commit author is the member (AGENTS.md, section 3).
- The pull request's "AI usage" section names the tool, what it generated and what you changed.
