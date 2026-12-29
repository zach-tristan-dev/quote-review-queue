# Quote Review Queue

Which quotes still need a follow-up? This offline Python example uses SQLite to keep a quote off the review list once a reply or booking arrives, even if the original quote arrives later.

**[Download the project](https://github.com/zach-tristan-dev/quote-review-queue/archive/refs/heads/main.zip)** · [Source](quote_queue.py) · [Tests](test_quote_queue.py) · [More projects](https://github.com/zach-tristan-dev/project-portfolio)

## Run locally

Unzip the project, open a terminal in the folder containing `quote_queue.py` and use Python 3.11 or later. The demo uses the standard library, runs in memory and sends no messages.

```sh
python quote_queue.py
```

Read the last column after each event. Only Q101 should ever need review.

| Event | For review | Why |
| --- | --- | --- |
| Q101 arrives | Q101 | The first receipt opens a draft. |
| Q101 arrives again | Q101 | The same event ID is a retry. |
| Q102 is booked | Q101 | The booking closes Q102 immediately. |
| Q102 arrives | Q101 | An earlier booking still counts. |
| Q101 gets a reply | Empty | Both quotes are closed. |

## How it works

Start at [`demo()` in quote_queue.py](quote_queue.py). It calls `record()` to save each event and `pending()` to read the SQLite view. Each quote appears at most once. A reply or booking permanently closes that quote ID, so reopened work needs a new ID.

If an event ID is reused for different data, the entire batch rolls back. To keep events between runs, pass a local file path to `open_queue("events.sqlite3")`. Keep real customer data out of examples and commits.

## Run the tests

```sh
python -m unittest -v test_quote_queue
```

Expect five tests to pass. They cover retries, twelve delivery orders, conflicting IDs, invalid records and reopening a saved database.

## Follow the project

[Changes](CHANGELOG.md) · [Test runs](https://github.com/zach-tristan-dev/quote-review-queue/actions/workflows/checks.yml) · [Report a bug](https://github.com/zach-tristan-dev/quote-review-queue/issues) · [Security reporting](SECURITY.md)

No open-source licence is specified. Please ask the maintainer about reuse.

Built with AI assistance by [Zach Tristan](https://github.com/zach-tristan-dev) · Kyeree Industries
