# Writing style changes in Glean (local record)

Live text sits in the Glean draft of Outlook Action Board V2, sub-agents style-profiler and draft-writer. Applied on 7 Dec 2026 in three rounds. Each pair below is the old text and the text that replaced it, then any paragraph added.

## Round 1, style-profiler (60 mails, phrase and example rows)

Replaced: or 30 when none is named.

With: or 60 when none is named.

Replaced: AUTO: do BUILD with these differences. TARGET is 30

With: AUTO: do BUILD with these differences. TARGET is 60

Replaced: Do not copy any sentence into the notes.

With: Do not copy any sentence into the notes. The only text kept from mails is the phrase and example candidates of step 4b, masked as step 4b says.

Replaced: Then the kept rule rows. Then meta.mails_read

With: Then the phrase and example rows of step 4b, in the order phrase.openers, phrase.closers, phrase.asks, phrase.links, phrase.thanks, example.1 to example.6, leaving out a row that has no value. Then the kept rule rows. Then meta.mails_read

Replaced: never a rule row and never a meta row, and say so

With: never a rule row, a meta row, a phrase row or an example row, and say so

Replaced: Before the write, scan every value you wrote outside the meta rows

With: The phrase and example rows are the one exception to the pattern rule above: they keep the user's own words, masked as step 4b says. Before the write, scan every value you wrote outside the meta rows

Replaced: any capitalized word after the first word that is not a greeting or sign-off word,

With: any capitalized word after the first word that is not a greeting or sign-off word, the word I, a placeholder in square brackets or the first word after " / " or " | ",

Replaced: thanks. or rule. and then take the first free row

With: thanks., phrase., example. or rule. and then take the first free row

Replaced: Otherwise answer in plain words, in at most 12 lines: what the baseline rows say, then one line for each context cell that has rows, skipping rows with a blank key.

With: Otherwise answer in plain words, in at most 14 lines: what the baseline rows say, then one line for each context cell that has rows, skipping rows with a blank key, then one line with the phrase openers and closers and one line with example.1.

Added after the paragraph ending "goes only in urgent.notes.":

BUILD, step 4b, the user's own wording. From the usable mails, collect the user's recurring phrases and a few whole mails, written exactly as the user wrote them (same case, short forms, & signs and line breaks), then masked. Five phrase rows: phrase.openers (first lines after the greeting), phrase.closers (last lines before the sign-off), phrase.asks (how the user asks for something), phrase.links (how the user frames an update or introduces a list), phrase.thanks (thanks and apology wording). Each holds up to 5 phrases of 2 to 12 words, separated by " | ", and each phrase shows in at least 2 usable mails. Six example rows, example.1 to example.6: one whole short mail of at most 70 words, from the greeting to the sign-off, with each line break written as " / ", one per kind in this order: request, update with bullets, quick reply, urgent, thanks, follow-up, taking for each kind the mail most typical of the user and skipping a kind with no mail. Masking, applied to every phrase and example: a person's name becomes [name] (the user's own first name in the sign-off stays), a date, weekday or time becomes [date], a number becomes [number], and a company, product, customer, project or topic word becomes [thing]. Drop a phrase or example that would still hold an email address, a link or anything the skip list of step 3 names, or whose placeholders outnumber its other words.

## Round 1, draft-writer (write like the example, self-check)

Replaced: never copy a sentence or figure from a note into a draft,

With: never copy a sentence or figure from a note into a draft (the phrase. and example. rows of the next paragraph are the exception),

Added after the paragraph ending "and never mention the style in a draft.":

Your wording: rows whose key starts with phrase. or example. hold the user's own wording, masked with [name], [date], [number] and [thing]. When they exist, pick the example of the same kind as the item (request, update, quick reply, urgent, thanks or follow-up, else the closest) and write the draft the way that example is written: the same greeting and sign-off form, the same line breaks (" / " in a row is a line break), case, short forms and & signs, and a length between half and twice the example's length. Open with a phrase from phrase.openers when one fits, and use phrase.closers, phrase.asks and phrase.thanks word for word where they fit. Never copy a placeholder, and take every fact from the current thread only. Before the draft call, check the draft against the rows: greeting form, sign-off, length, softeners, punctuation and line breaks, and rewrite it once when any of them is off.

## Round 2, style-profiler (sign-off per cell, lighter masking)

Replaced: A cell note counts as different from the baseline when the habit is at least twice as common, or at most half as common, in the cell.

With: A cell note counts as different from the baseline when the habit is at least twice as common, or at most half as common, in the cell. Always compare the sign-off word on its own: when one sign-off word (such as Thanks or Regards) closes at least three quarters of a cell's mails and its share in the cell is at least 20 points higher than in the baseline, the cell's sign-off differs and gets its own signoff row naming that word, for example "Regards, then own first name".

Replaced: and a company, product, customer, project or topic word becomes [thing].

With: and a company, product, customer, project or topic name becomes [thing]. Ordinary words stay as written, such as second, login, demo, report, sheet, call, budget or release, and only proper names, codes and figures are masked.

## Round 2, draft-writer (line breaks, cell sign-off)

Replaced: and a length between half and twice the example's length.

With: and a length between half and twice the example's length. Write the body with real line breaks where the example has them: the greeting on its own line, each sentence or bullet of the body on its own line, a blank line, then the sign-off word with its comma on one line and the first name on the next line when the example has one. When the item's context cell has its own signoff row, use that sign-off instead of the example's.

Replaced: greeting form, sign-off, length, softeners, punctuation and line breaks, and rewrite it once

With: greeting form, sign-off (the cell's signoff row first), length, softeners, punctuation and line breaks, and rewrite it once

## Round 3, draft-writer (line breaks as <br>)

Replaced: Write the body with real line breaks where the example has them:

With: Write the body with line breaks where the example has them, and write every line break in the draft text as <br> (a blank line as <br><br>), never as a newline, because the draft tools turn newlines into spaces:

Why round 3: the Outlook draft tools turn newline characters into spaces. A test draft written with <br> kept its line breaks, one written with newlines came out on one line.

## Round 4, style-profiler and draft-writer (comma, blank lines, VIP names)

style-profiler, replaced: with each line break written as " / ", one per kind

With: with each line break written as " / " and each blank line as " // ", keeping the greeting and sign-off punctuation exactly as written (a comma after the greeting name stays), one per kind

style-profiler, replaced: or a display name equal to the entry, ignoring case)

With: or a display name equal to the entry or starting with the entry and a space, ignoring case, so an entry dana matches Dana Whitfield)

draft-writer, replaced: the same greeting and sign-off form, the same line breaks (" / " in a row is a line break),

With: the same greeting and sign-off form (keep the comma after the greeting name when the user writes one), the same line breaks (" / " in a row is a line break and " // " a blank line),

draft-writer, replaced: each sentence or bullet of the body on its own line, a blank line, then the sign-off word

With: each sentence or bullet of the body on its own line, always a blank line (<br><br>) even when the example shows none, then the sign-off word

Why round 4: the clean run dropped the comma after the greeting name, left no blank line before the sign-off, and found no VIP mails because the VIP entries are first names.

## Round 5, style-profiler and draft-writer (VIP addresses, no blank after greeting)

style-profiler: a VIP entry now also matches an address whose part before the @ starts with the entry and a dot, so an entry dana matches dana.whitfield@corp.com.

draft-writer: the greeting sits on its own line with the first body line directly under it, with no blank line after the greeting unless the example has one.

Why round 5: the sent test mails show bare addresses as display names, so the name match alone found no VIP mails, and drafts had a blank line after the greeting.

Result of the clean run after round 5: drafts keep the comma after the greeting, have no blank line after it, and have a blank line before "Thanks, Kishan". The VIP group (Dana with Regards, Alice with Thanks) came out "same as the baseline", because the two VIPs sign off differently and neither word reaches three quarters of the group. A Dana reply would end "Thanks, Kishan", not "Regards, Kishan".
