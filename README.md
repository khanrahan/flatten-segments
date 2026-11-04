# Flatten Segments
Plugin for [Autodesk Flame software](http://www.autodesk.com/products/flame).

Takes vertically stacked segments and flattens them to just the top most segments.

![screenshot](flatten_segments_demo.gif)

## Compatibility
|Script Version|Flame Version|
|---|---|
|v2.X.X|Flame 2025 and up|
|v1.X.X|Flame 2023 up to 2024.2|

## Installation
Download the latest release from [Github](https://github.com/khanrahan/flatten-segments/releases).

Extract the zip and copy the `flatten-segments-#.#.#/` folder to the appropriate location below:

### Flame 2025 and newer
To make available to all users on the workstation, copy the folder to `/opt/Autodesk/shared/python/`

For specific users, copy the folder to the appropriate path below...
|Platform|Path|
|---|---|
|Linux|`/home/<user_name>/flame/python/`|
|Mac|`/Users/<user_name>/Library/Preferences/Autodesk/flame/python/`|

**Upgrading from an earlier release?** Delete the old single `flatten_segments.py` from your python folder first.  Otherwise Flame loads both copies and the menu item shows up twice.

### Flame 2023.3.2 up to 2024.2
These versions use the older v1.X.X releases, which are a single script.

To make available to all users on the workstation, copy `flatten_segments.py` to `/opt/Autodesk/shared/python/`

For specific users, copy `flatten_segments.py` to `/opt/Autodesk/user/<user name>/python/`

### Last Step
Finally, inside of Flame, go to Flame (fish) menu `->` Python `->` Rescan Python Hooks

## Menus
- Right-click selected segments in the Timeline `->` Edit... `->` Flatten Segments

## Acknowledgements
UI Templates courtesy of [pyflame.com](http://www.pyflame.com)
