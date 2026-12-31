# blood-small-tools

Three little command line tools written in [Blood](https://github.com/anomalyco/blood), a very new language,
each with a plain Python twin that does exactly the same job.

> **Experimental.** Blood is an early alpha and changes every few days. These were made with **0.0.26** and may not
> build on a newer one. They were tested on one Linux PC (Ubuntu 24.04), so they might not work for you.
> Don't make them the only copy of anything you care about.

| Tool | What it does | Blood or Python? |
|---|---|---|
| [squeeze](squeeze) | Shortens a long log and keeps the errors | **Blood**, about 10 times faster |
| [notebook](notebook) | Numbers your notes and finds the *current* one, even if you searched for the old one | **Blood**, about 3 times faster to search |
| [news](news) | Shows what changed in a notes folder since you last looked | Either. Blood is faster, but you won't feel it |

They have no extra packages. squeeze can't open files at all: Blood's compiler checks that from its package file.
None of the three uses the network.

## Try one

The Python versions need only Python 3.10 or newer:

    python3 squeeze/squeeze.py < some-long.log

For the Blood versions, install Blood 0.0.26 yourself from its own page, then:

    ./build.sh          # builds all three and runs the tests, installs nothing

If a Blood version ever breaks, use the .py one. Same options, same output, same files, so there's nothing to convert.

## How we know the two versions match

Both have to pass the same tests, which were written before the tools. Then `checks/` makes up thousands of
messy inputs (broken text, odd names, damaged files) and stops at the first difference. That found one real
mistake, and it was in the Python version. Timings and how they were taken are in [COMPARISON.md](COMPARISON.md).

## Help out

- Tell us if it doesn't build or a result looks wrong: your system, your Blood version, and the smallest input that shows it.
- Not tried yet: Mac, Windows, newer Blood versions, really big notes folders.
- Good first changes: more trouble words for squeeze, other note types for notebook.
- Please keep both versions in step. `./build.sh` tells you if they aren't.

Made at home for fun, with a lot of AI help. Free to use however you like, see LICENSE.
