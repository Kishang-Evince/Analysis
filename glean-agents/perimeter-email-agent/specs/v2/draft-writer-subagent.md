# draft-writer sub-agent (local copy)

The live text sits in the Glean draft of Outlook Action Board V2. On 4 Dec 2026 one paragraph was added after the reply and follow-up rule, because run A failed all five drafts: the test personas send with a Reply-To at yopmail, Create a draft reply addresses the Reply-To, and the sub-agent refused it as someone not on the thread. The added paragraph:

Reply-To: when the message you read has a Reply-To address that differs from its sender, that address is on the thread only when it is the same person, which means every part of the name before the @ of the sender's address is also in the name before the @ of the Reply-To address (alice.morgan@corp.com and alice.morgan.test@yopmail.com). Then create the reply draft as usual. Otherwise create a new draft with Create email draft to the sender's address only, with the original subject (one "Re: " in front, none added when it already starts with "Re:"). Never answer failed only because of a Reply-To address.

The rest of the text matches stage-39-draft-writer.md in specs, except that the live first line says "a sub-agent of the main agent".

Added the same day, after run A2 wrote "send my comments today" in a draft, at the end of the sentence that ends with for example "I will send it by [fill in]".:

A date or time in the ask is not the user's promise: write "by [fill in]", never "today", "tomorrow" or a weekday the user did not write, for example "I will review the board pack and send my comments by [fill in]".
