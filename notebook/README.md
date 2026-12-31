# notebook

Puts a number on every note in a folder, oldest to newest, so you (or an AI helper) can find the *current* one fast.

    notebook NOTES rebuild               write NOTES/INDEX-NUMBERED.md
    notebook NOTES search garden plan    find notes by title or path, current ones first
    notebook NOTES show 12               print note 12, plus what it replaced and what replaced it
    notebook NOTES check                 has anything changed since the index was made?

Options go before the word: `--index FILE` keeps the index somewhere else, `--skip NAME` leaves out a folder (repeat for more).

Notes are .md and .txt files. Three optional lines near the top of a note help it:

    Date: 2027-01-05
    Status: current            (or superseded, or historical)
    Supersedes: old/plan.md    (more than one: a.md; b.md)

The useful part is Supersedes. If your search only matches an old note, the note that replaced it is shown too, on top,
marked "Linked via". Without a Date: line it looks for a date in the path, then in the text.

It never changes a note. The only file it writes is the index, and it won't overwrite a file that isn't one.
`show` prints a note only if it still matches the index. Links, `.git` and `node_modules` are skipped.
