---
name: browser-tts
description: Always active. Handles the 。。。 trigger — when the user's message ends with 。。。, generate a TTS audio reply and play it via PowerShell SoundPlayer. Uses Qwen TTS Realtime with a custom voice clone.
---

# Browser TTS Skill

## Trigger

When the user's message ends with `。。。` (three Chinese periods), this skill activates.

## Rules

- Strip the trailing `。。。` before interpreting the user's intent — treat it as invisible.
- Reply normally in text as usual.
- After composing the reply text, generate TTS audio and play it via PowerShell.
- This rule applies in ALL sessions and ALL agents.

## Workflow

### Step 1 — Generate and play audio

Run the full block via `exec` (PowerShell):

```powershell
$b64 = & "C:\Users\panyi\.openclaw\workspace\.venv\Scripts\python.exe" `
  "C:\Users\panyi\.openclaw\skills\browser-tts\scripts\generate_tts.py" `
  "<reply text>" 2>$null

$bytes = [Convert]::FromBase64String($b64.Trim())
$tmp = "$env:TEMP\tts_out.wav"
[IO.File]::WriteAllBytes($tmp, $bytes)

$player = New-Object System.Media.SoundPlayer $tmp
$player.PlaySync()
```

`PlaySync()` blocks until playback finishes. No browser, no HTTP server needed.

## Model & Voice

- Model: `qwen3-tts-vc-realtime-2026-01-15`
- Voice: `qwen-tts-vc-yanziniang-voice-20260322115028997-93a2`
- API key: loaded from env `DASHSCOPE_API_KEY` or `~/.openclaw/workspace/.env`

## Error handling

- If the script exits non-zero, log the stderr and skip audio — still send the text reply.
- Never let TTS failure block the text response.
