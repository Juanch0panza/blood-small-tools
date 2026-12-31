# news

"What changed in my notes since I last looked?" Good for a person, and for an AI helper starting a new day.

    news NOTES_FOLDER BOOKMARK_FILE            show what's new, then move the bookmark
    news NOTES_FOLDER BOOKMARK_FILE --peek     show it, leave the bookmark alone

    2 new, 1 changed, 1 moved, 0 gone since last time.
    NEW      plans/garden.md | Garden plan | Status: current | Supersedes: old/garden.md
    CHANGED  todo.md | Things to do
    MOVED    inbox/idea.md -> ideas/idea.md | An idea

It looks at .md and .txt files in the folder and its subfolders. It goes by what's in a file, not its date,
so opening or copying files doesn't count as a change. Status: and Supersedes: lines near the top are shown when present.

It never writes in your notes. The one file it writes is the bookmark, and it won't overwrite a file that isn't one.
Links are not followed. `.git` and `node_modules` are skipped, `--skip NAME` skips more folders. `--max N` shows N lines (50).
If a file or folder can't be read, it says so and doesn't call it gone.
