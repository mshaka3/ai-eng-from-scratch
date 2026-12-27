# Hints · M2 Protocols

Open one hint at a time.

<details><summary>Hint 1: the Protocol's methods</summary>

Inside a Protocol, write each method's signature as you would in a normal class and use `...` as the whole body. Don't forget `self`.
</details>

<details><summary>Hint 2: a script you can consume</summary>

Store `list(replies)` on the instance in `__init__`. Taking the next reply is then `self._replies.pop(0)`, after checking that the list isn't empty.
</details>

<details><summary>Hint 3: shared logic</summary>

`complete` and `stream` both "take the next reply and record the call". Put that in one private helper method (by convention its name starts with `_`) and call it from both.
</details>

<details><summary>Hint 4: chunks</summary>

`range(0, len(reply), chunk_size)` gives the start of every chunk, and `reply[start:start + chunk_size]` never goes out of range, even at the end. Collect the chunks in a list and `return iter(that_list)`.
</details>

<details><summary>Hint 5: the most recent user message</summary>

`reversed(messages)` walks a sequence from the end. Return from inside the loop as soon as you find a match, and raise after the loop.
</details>
