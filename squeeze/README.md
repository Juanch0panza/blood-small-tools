# squeeze

Makes a long log short enough to read (or to paste to an AI) without losing the errors.

    some-command 2>&1 | squeeze
    some-command 2>&1 | squeeze --max 80

What it does, in order:

1. Takes out colors, cursor codes and progress bars that redraw one line.
2. Folds 4 or more lines in a row that differ only in numbers into one line and a count.
   Trouble lines (error, fail, warn, denied and so on) fold only when they are exactly the same.
3. If it's still longer than the limit (200 lines), keeps the start, the end, and every trouble line
   with two lines around it. If there are more trouble lines than the limit, it keeps the first and last ones.
4. Cuts any line over 2,000 bytes.
5. Says at the bottom how many lines went in and out. A log that needed nothing comes out byte for byte the same.

It reads only what you pipe in. It opens no files and has no network access.
It can't know your command failed: in a script use `set -o pipefail`.
