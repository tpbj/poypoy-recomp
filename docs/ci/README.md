# A proposed release workflow (not active)

`release.yml.proposal` is a GitHub Actions workflow that **has never been run**. It is kept
here, outside `.github/workflows/`, so that pushing the repository cannot start it.

What it would do: on a manual trigger or a `v*` tag, build the game on GitHub's Linux,
Windows and macOS runners from the committed `generated/` C (no game data involved), package
each as a ZIP with the framework's "prebuilt" packager (`scripts/package_prebuilt_release.sh`),
check the ZIPs for local paths and stray data, and create a **draft** release.

What it would **not** do: produce the three public files the README links to
(`PoyPoy-windows-x64-setup.exe`, `PoyPoy-windows-x64-portable.zip`,
`PoyPoy-linux-x86_64.AppImage`). Its artefacts are plain ZIPs under other names
(`PoyPoy-Recompiled-<platform>.zip`), without installer, without AppImage and without
profile-guided optimisation. Releases are therefore made by hand for now:
[../RELEASING.md](../RELEASING.md).

## Before anyone installs it

It is the framework's template filled in for this title and brought up to current action
versions; that is all that is known about it. Expect the first runs to fail. Known unknowns:

- whether the framework's `check_generated.sh`, `check_bios_stamps.sh`, its Vulkan-headers
  requirement and the older packager `package_game_release.sh` accept this title;
- whether swapping in the player `game.toml` before configure upsets the packager's checks;
- whether the framework's composite actions (`build-emitters`, `fetch-toolchain`) work on
  today's runner images, and whether the MSYS2 package set still matches;
- build time (a guess: 30 to 60 minutes per platform);
- the Linux ZIP would need a newer system (built on Ubuntu 24.04) than the locally built
  AppImage;
- it needs the submodule URLs in `.gitmodules` to resolve, that is, both public forks must
  exist with their `poypoy` branches pushed;
- macOS has never been built at all.

To try it: copy the file to `.github/workflows/release.yml` on a branch, push, and run it
from the Actions tab with `publish` off. Fix what fails before trusting anything it
produces, and before making the README point at its files rename them to the stable names
above (or change the README).

No disc image, BIOS dump or secret is needed by, or may be given to, this workflow.
