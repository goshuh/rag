# RAG Example

## Advice

Feel free to use LLM to read `main.py` first to understand what's going on!

You might also need to copy (link) the `chroma` directory under your `~/.cache`
if you are in a network-constrained environment.

## Basic usage

Start serving as a MCP server:

```sh
./run --doc-dir doc --db-dir db
```

Update (initialize) the Chroma database (delete stale entries that are not in
`doc`, and insert new entries in `doc` that have not been inserted to the
database yet):

```sh
./run --doc-dir doc --db-dir db --db-update
```

Delete a key `KEY` (and all associated values) from the Chroma database (nothing
happens if `KEY` is currently in the database):

```sh
./run --doc-dir doc --db-dir db --db-delete KEY
```

Get some help:
```sh
./run --help
```

You can vary `--doc-max-tokens-per-chunk` to test which value works best for
your document. You can remove an inserted key and re-insert it with
`--db-delete` and then `--db-update`, or you can simply delete the entire `db`
directory to restart again.

## Configure OpenCode to use the MCP server

In `~/.config/opencode/opencode.jsonc`, add

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "chroma": {
      "type":     "local",
      "command": ["/PATH/TO/run", "--doc-dir", "doc", "--db-dir", "db"],
      "enabled":   true,
    }
  }
}
```
