# AI Prompt & Conversation Exports

This directory contains the unedited AI conversation exports used during the **EventPulse – Event Ticket Booking System** assessment, per the Incubyte AI Usage Policy.

## Included Exports

| Tool | File | Status | Notes |
| --- | --- | --- | --- |
| **Antigravity** | `antigravity_transcript_9568cf25-f8ac-4a21-9d96-47986debf475.jsonl` | Included | Complete native JSONL transcript (`601` records) copied verbatim from the Antigravity session logs with formatting, timestamps, and message order preserved. Only the PostgreSQL password and `.env` JWT secret were redacted (`[REDACTED_DB_PASSWORD]`, `[REDACTED_JWT_SECRET]`). |
| **ChatGPT** *(if used for roadmap planning)* | *(not yet present)* | **Missing — add manually** | Not exported automatically from browser/external ChatGPT sessions. |

## Missing History & How to Add Manually

1. **ChatGPT Planning Conversation (Missing):**
   - Open your ChatGPT conversation where the project roadmap was planned.
   - Export or copy the **complete, unedited** conversation into `prompts/` (for example, `prompts/chatgpt_planning_session.md` or `.json` / `.txt` as exported by ChatGPT, or a public share link file if used).
   - Redact any personal information or credentials if present, without summarizing or shortening the messages.

2. **Final Antigravity Turns (Optional Refresh):**
   - Because `antigravity_transcript_9568cf25-f8ac-4a21-9d96-47986debf475.jsonl` was copied before this session closed, you may re-copy the final `transcript_full.jsonl` after ending your session (re-applying credential redaction for any `.env` password/secret) so the very last turn is also captured.
