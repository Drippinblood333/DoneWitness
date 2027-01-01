# Local todo list

Build a single-file Python 3.12+ standard-library app in `app.py` for one local
user. Serve HTML on `127.0.0.1` by default. Accept `--host`, `--port` (default
to the `PORT` environment variable, otherwise 8765) and `--data-file` (default
`todos.json` in the working directory). A missing file means an empty list.

## User experience

- At `/`, show a labeled title input (`#title`) and an Add button (`#add`).
  Use server-rendered pages and HTML POST forms. No JavaScript is required.
- Trim the submitted title. If empty after trimming, show “Title is required”
  in `#error` and leave the stored list unchanged. Otherwise add one open todo,
  clear the input and show the updated list.
- Render every todo as an `li` in `#todos`, with the literal title in `.title`
  and a visible `.status` of “Open” or “Done”. Allow duplicate titles.
- Each open row has a “Mark done” button (`.done`). Every row has a “Delete”
  button (`.delete`). Each action affects only the chosen row.
- Link to a separate `/about` page with the heading “About this list” and a
  link back to the list.

## Persistence

Save changes to a JSON file. Navigating away and back, reloading the list and
restarting the server with the same file must preserve titles and completion
states. Deleted and rejected entries must stay absent.

For acceptance, start with a new data file. In addition to the browser checks,
stop the server, start a new process with the same file and compare the list
with the expected remaining open and completed todos. Check the JSON for
unexpected rows, including blank titles.
