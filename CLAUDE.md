# Flatten Segments

Autodesk Flame 2025+ Timeline plugin (Python 3.11, PySide6). It takes
vertically stacked segments and flattens them to just the top most
segments. It follows the layout of `../continue-folder/` (see the
`flame-script-refactor` skill).

## Running things

- Tests: `.venv/bin/python -m pytest -q` (`python` is not on PATH).
- Lint: `ruff check .` (ruff is installed globally, not in `.venv`).
- `flame` and the bundled PySide6 only import inside Flame, so
  `flatten_segments.py` and the window/widget modules cannot be imported or
  run here. There is no model module, so `tests/test_version.py` is the only
  test; say so when a change touches anything it doesn't cover.

## Layout

All modules sit flat in the repo root, prefixed `flatten_segments_`, because
Flame loads every `flatten_segments*.py` from one folder.

- `flatten_segments.py`: entry point and controller (`FlattenSegments`), the
  Flame menu hook, and `TITLE` / `VERSION_INFO` / `SOURCE_KEEP` /
  `SOURCE_DISCARD` constants. The flattening lives in the controller.
- Window: `_window_main` (`WindowMain`). It emits Qt signals; the controller
  connects them, pushes in `sources` and reads `source_selected`.
- Widgets: `_pyflame_button`, `_pyflame_colors`, `_pyflame_label`,
  `_pyflame_push_button_menu`, `_pyflame_window_message`
  (`PyFlameWindowMessage`) plus `_pyflame_window_mixin` are copies of the
  pyflame-lib-knhn library (`../pyflame-lib-knhn/`, `master` branch), with
  only their imports renamed (`pyflame_window_mixin` →
  `_pyflame_window_mixin`). Fix them there first, then copy across.

## Conventions

- Module and class names use the same word order: `<script>_<group>_<thing>`
  → `<Group><Thing>` (`window_main` → `WindowMain`, `pyflame_button` →
  `PyFlameButton`). Methods go from the larger grouping to the modifier
  (`_segments_flatten`).
- Style is set in `pyproject.toml`: single quotes, Google docstrings, code
  lines ≤ 88, docstring lines ≤ 79.
- Get the Flame main window with `WindowMain.get_flame_parent()` (from
  `WindowMixin`) and print a message when it returns None. Don't write a
  controller copy of the lookup.
- Buttons have no callback; connect `clicked` to a small method that emits
  the window's own signal.
- Rename files with `git mv`, never a plain move.

## Leave as is

- The `flatten_segments.py` module docstring is a fixed Flame script header
  and fails D205/D212/D415 (silenced with `noqa`). Don't reformat it.
- The version appears in that header, in `VERSION_INFO` and in
  `pyproject.toml`. Bump all three together, along with `Update Date`.
  `tests/test_version.py` checks they match.
- `FlattenSegments._windows` stays a dict keyed `'parent'`, `'main'`.
- The flatten order matters. `_selection_process` sorts the segments by
  version and track, bottom to top, and `_segments_flatten` overwrites them
  onto the destination track in that order, so the top segments win.
- Discard deletes every version of the sequence except the new one, with
  `confirm=False`. That is why Ok asks for confirmation first when Discard
  is selected. Ok also refuses to run with no segments selected; gaps and
  transitions are filtered out, and an empty flatten plus Discard would
  empty the sequence.
- The steps at the end of `_selection_process` (Restore Selection, Restore
  Positioner) are commented with why they are needed. Keep the order.
