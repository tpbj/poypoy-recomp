# mods/ : the optional game changes

Three changes on top of the unchanged game, all **off by default**: Easier dive, Throw power
bar, Button layout. Players switch them on the start screen's Settings page; developers can
use `tools/mods.py`.

| Path | Content |
|---|---|
| `src/poypoy_revival.c` | the plugin: three small hooks into the game program |
| `src/poypoy_layouts.h` | the button-layout table (add a row to add a layout) |
| `preloaded/packages/poypoy.revival/1.0.0/manifest.toml` | features, options and labels as the framework's mod system sees them |

What each one does exactly, the hook sites, the evidence, and how to add another:
[docs/MODS.md](../docs/MODS.md).
