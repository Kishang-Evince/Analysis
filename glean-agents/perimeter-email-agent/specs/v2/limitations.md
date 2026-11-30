# Known limitation: extra artifact in chat

When the brief is emailed, the chat also shows a second card for the email file, next to the board. This is Glean's own Auto mode behavior when a sub-agent produces a file, not something our instructions create or can turn off. Confirmed with Glean's own research and one targeted test (told the sub-agent to never show the file content), which had no effect.

**Decision:** accepted, no support ticket filed. We tried renaming it to "Email Brief" three ways (the sub-agent's own name, the file it renders, telling it never to narrate the file), and none changed the card. It still shows "Brief" on screen. The one untested option left is the HTML page's own title text.
