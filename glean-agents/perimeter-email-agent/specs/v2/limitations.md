# Known limitation: extra artifact in chat

When the brief is emailed, the chat also shows a second card for the email file, next to the board. This is Glean's own Auto mode behavior when a sub-agent produces a file, not something our instructions create or can turn off. Confirmed with Glean's own research and one targeted test (told the sub-agent to never show the file content), which had no effect.

**Decision:** accepted. The card is now named "Email Brief" instead of "Brief" so it reads clearly next to "Action Board". No support ticket filed.
