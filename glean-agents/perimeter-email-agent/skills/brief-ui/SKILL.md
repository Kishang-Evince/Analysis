---
name: brief-ui
description: Makes the Outlook action board as HTML from one JSON file with one script, for the Glean chat (interactive, with Ignore and Undo buttons) and for the emailed brief (email safe). Use it in a chat after the board is written (Step 9), before sending the brief by email, and whenever Ignore N, Undo N or Redo N changes the board. Never write the board HTML by hand.
---

# Brief UI

The script makes the HTML. You write only the JSON, once per run. The email and the chat board use the same cards and sections, so they look alike. The file board.json always holds the board that is on screen in chat. Only the page action-board.html goes to /home/user/output. The board.json goes to /home/user/memory, because later chat messages (Ignore, Undo, Redo, Refresh) read it and /home/user/work is emptied between messages. Every other file of the run, such as bodies.json, classified.json, redo.json and run_started, goes to /home/user/work. Glean lists neither folder as files created. Run mkdir -p /home/user/work /home/user/memory before the first write, and never write a note or log file to /home/user/output.

## Draw the board in chat (Step 9, chat only)

1. Write the board as one JSON object to /home/user/memory/board.json. The keys are in references/data_schema.md. Put the number of items that the filter of the skill ignore-actions left out in hidden. Write vipLine as plain text with no markdown marks and no semicolons. Put the conversationId of every card in cid. Put the key message's webLink (fetched in Step 1) in link, so the chat board can show its Open in Outlook button. Put the id of this chat in chatId: the 32 character code after /chat/ in the address of this chat. If you cannot tell it, leave chatId out. When the render script prints a note that chatId is missing, write the key and run the command again.
2. Run: python3 scripts/render.py /home/user/memory/board.json /home/user/output/action-board.html --mode chat. It writes the page and prints one line of JSON: cards, sections, ignored, hidden, labeled, dropped, buttons, numbers (the number, subject and section of every card) and bytes. On a structural error it prints "error: PATH: MESSAGE" and exits with code 2.
3. Compare the line with the JSON: cards equals the cards of must, waitingYou, waiting and review together. The numbers list is the numbering of the board for Ignore N and Undo N.
4. Open the page with the tool Open File In Canvas and show it as the board. Do not copy or retype its HTML and do not write the markdown board in the reply.
5. When the script exits with code 3 it printed the rows it refused and did not draw the page. A line that starts with ask is a greeting means that card's ask is only a salutation: write the request itself and run the command again. For the other rows the completeness gate refused, look at each listed row again, add its card to board.json or a valid reason (a code, a colon and the words) to classified.json, and run the same command again. Never write the markdown board to get around it. When the script exits with code 2 or the page cannot be opened, show the board in markdown as board-layout-v2 says, and say nothing about the script.

## Build the email (sub-agent email-brief)

1. Write the board as one JSON object to a file, for example board.json. The keys are in references/data_schema.md.
2. Run: python3 scripts/render.py board.json brief.html --mode email. It writes brief.html and prints one summary line: cards, sections, commitment_rows, meeting_cards and bytes. On a structural error it prints "error: PATH: MESSAGE" and exits with code 2.
3. Compare the summary with the JSON: cards equals the cards of must, waitingYou, waiting and review together, and sections gives the same number per section.
4. Use the content of brief.html unchanged as the email body, with is_html true.

The script adds the one button "Glean Agent" to an email that has items, and an "Outlook" button on every email card that has a link. The chat board shows "Open in Outlook" on a card that has a link and has no Glean link. Never add, change or remove a link yourself.

## After Ignore N, Ignore N,N,N or Undo N (chat only)

Run this after the skill ignore-actions has marked or restored the emails. Use the numbers of the board on screen.

- Ignore: python3 scripts/render.py /home/user/memory/board.json /home/user/output/action-board.html --mode chat --ignore N. Give every number of the command, for example --ignore 3,5,7. Cards of one item with duplicates and cards of different items are both fine in one list.
- Undo: the same command with --undo N or --undo N,N (several at once), where each N is a number in the grid "Ignored this session".
- The script takes the cards out (or puts them back), renumbers the board, keeps the list "Ignored this session" and the note "Ignored items hidden: N", and rewrites board.json. Then open the page again with Open File In Canvas.
- Never edit board.json by hand and never write the markdown board for these commands.

## Reply drafts on the board (chat only)

When the run listed the Drafts folder (Step 8E), the script finds each draft itself and shows it on its card beside the mail it answers, with a Re-write box. Never copy a draft into board.json. The board has no Send button: the user sends drafts from Outlook.

- Before draft-writer runs (Step 8E), python3 /home/user/skills/brief-ui/scripts/render.py /home/user/memory/board.json --existing-drafts prints which cards already have a draft. It changes nothing. A draft belongs to a card only by an exact match: the same conversation, or the same subject, an exact address of the mail it answers and created after that mail. A draft two cards could own belongs to neither and is listed under ambiguousDrafts.
- Redo N: note (the skill ignore-actions handles it). First run python3 /home/user/skills/brief-ui/scripts/render.py /home/user/memory/board.json --show-drafts N, with every number of the command, for example --show-drafts 2,5. It prints one JSON line per card: n, found, draftId, to, subject, current (the draft text now), original (the mail it answers) and originalFrom.
- After the drafts are updated in Outlook, write the new texts to /home/user/work/redo.json as one JSON object of card number to plain text, with a real line break between lines, for example {"2": "Hi Bob,\nThursday works.\n\nThanks,\nKishan"}. Then run python3 /home/user/skills/brief-ui/scripts/render.py /home/user/memory/board.json /home/user/output/action-board.html --mode chat --redo /home/user/work/redo.json and open the page again with Open File In Canvas. Those cards show Rewritten with the new text. A draft the user deleted in Outlook: run the same command with --drop-drafts N (several numbers like 2,5) in place of --redo. The script takes the draft off those cards for good, even though the saved list of drafts still holds it. Then open the page again with Open File In Canvas.

## Commitments in the chat board

Each open commitment row that has a cid shows a Select box and is numbered after the cards, mine first and then others owe me, so Ignore N and Undo N work on a row the same way as on a card. The script prints the numbers. A row without a cid has a number but no Select box. The email shows the rows without any control.

## Rules

- Never write, edit or shorten the HTML. Never add JavaScript, forms, iframes or external files. The email mode has no script, iframe, form or button.
- Never number the cards, work out days or counts, or add a button. The script does it.
- When the gate of the skill triage-board refused the board, board.json says gate refused and the script draws and mails nothing. Fix the rows the gate named and run the gate again.
- The script sorts the cards of each section by the earliest due date, no due date last, and on the same date VIP or topic cards first. Waiting on others puts the longest wait first.
- Escaping is done by the script. Put plain text values in the JSON. A missing value is written as "not given" by the script, never by you: when you do not have a value, omit the key or leave it empty, never write the literal text "not given" yourself. Never put a secret in a value.
- There is one board, with every section the SHOW_ settings leave on. The script writes the KPI tiles (one per section shown) and the title (Daily brief) itself, never write them. When SHOW_LEFT_OUT is no, put leftOut in hide. The script then drops the list and the summary line from both pages.
- The chat buttons only send the chat message Ignore N, Ignore N,N,N, Undo N or Redo N: note. The command itself is handled by the skill ignore-actions, never by this skill.
- Never use an em dash or a semicolon in any text.

## Resources

- scripts/render.py: the renderer, with the modes email and chat.
- scripts/components.py: the logic both modes share, including the KPI numbers.
- scripts/drafts.py: finds the reply drafts, puts them on their cards and takes the re-written text.
- scripts/chat_ui.py and scripts/email_ui.py: the chat page and the email.
- assets/: the stylesheets and the chat script.
- references/data_schema.md: the JSON contract.
