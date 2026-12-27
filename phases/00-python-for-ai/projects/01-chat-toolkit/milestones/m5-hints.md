# Hints · M5 Chat loop

Open one hint at a time.

<details><summary>Hint 1: validating <code>text</code> before calling the client</summary>

Create the user `Message` first, in a local variable. Its `__post_init__` from M1 already raises `TypeError` for non-string content, before anything else happens.
</details>

<details><summary>Hint 2: sending the new message without adding it yet</summary>

Pass the client a new list: the conversation's messages plus the user message. Append to `conversation.messages` only after the client has returned.
</details>

<details><summary>Hint 3: collecting a streamed reply</summary>

Inside `chat_stream`, keep a local list of chunks. Append each chunk to it, then `yield` it. After the loop, `"".join(chunks)` is the full reply.
</details>

<details><summary>Hint 4: where the commit goes in <code>chat_stream</code></summary>

Put it after the `for` loop, not in a `finally:` block. Code after the loop runs only when the stream finished normally, which is exactly when the turn succeeded.
</details>

<details><summary>Hint 5: <code>send</code> and failures</summary>

If `chat` raises, the line after it (the save) never runs. You don't need a `try` at all.
</details>

<details><summary>Hint 6: <code>resume</code></summary>

`Path(path).exists()` decides between `cls(client, path, load_conversation(path))` and `cls(client, path)`.
</details>
