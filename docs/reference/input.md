# Scanner input

A scanner sends a barcode as keys, like a keyboard. This page lists how barcode-server turns those keys into the text
of the `barcode` of an [event](api.md#events).

barcode-server reads the keys as a keyboard with the **US layout** would type them, whatever layout the computer
uses. A scanner set to another layout, German for example, sends the keys of that layout: the `Z` of a German keyboard
is the `Y` of a US one, so a barcode with a "Z" arrives with a "y". Set the scanner to the US layout; the manual of
most scanners has a barcode that does that.

## Keys that end or change the barcode

| Key | Effect |
|---|---|
| ++enter++, ++num-enter++ | Ends the barcode, when the key is released. An empty barcode is ignored. |
| ++shift++ (left or right) | While held: upper case letters, and the symbols of the US layout, see below. |
| ++backspace++ | Removes the last character, both when the key goes down and when it is released: one press removes two characters. |
| ++alt++ and digits | An Alt code: hold ++alt++, type the decimal code of an ASCII character, release ++alt++. ++alt++ and `65` is `A`. Only the codes 16 to 127 work; others give no character or a wrong one. |

++caps-lock++ doesn't change the case; it adds the word `capslock` to the barcode, see [Other keys](#other-keys).

## Characters

A character is added when its key goes down; a key held down adds it once.

| Keys | Without Shift | With Shift |
|---|---|---|
| ++a++ to ++z++ | `a` to `z` | `A` to `Z` |
| ++1++ to ++0++ | `1` to `0` | `!` `@` `#` `$` `%` `^` `&` `*` `(` `)` |
| ++num0++ to ++num9++ | `0` to `9` | as the digits above |
| ++space++ | a space | a space |
| ++minus++, ++num-minus++ | `-` | `_` |
| ++equal++, ++num-equal++ | `=` | `+` |
| ++num-plus++ | `+` | `+` |
| ++num-asterisk++ | `*` | `*` |
| the `(`, `)` and `±` keys of a keypad | `(`, `)`, `+-` | the same |
| a `?` key (`KEY_QUESTION`) | `?` | `?` |
| ++comma++, the `,` of a keypad | `,` | `<` |
| ++period++, ++num-separator++ | `.` | `>` |
| ++slash++, ++num-slash++ | `/` | `?` |
| ++backslash++ | `\` | `|` |
| ++semicolon++ | `;` | `:` |
| the `'` key | `'` | `"` |
| ++grave++ | `` ` `` | `~` |
| ++bracket-left++ | `[` | `{` |
| ++bracket-right++ | `]` | `}` |
| ++arrow-down++ | a line break | a line break |

## Other keys

Any other key adds its Linux key name without the `KEY_` in front, in lower case (upper case while Shift is held), and logs a warning
"Unhandled Keycode". ++tab++ adds `tab`, ++ctrl++ adds `leftctrl`, ++caps-lock++ adds `capslock`. If barcodes arrive
with such words in them, the scanner sends keys barcode-server doesn't expect: set it to send plain characters and
Enter only.
