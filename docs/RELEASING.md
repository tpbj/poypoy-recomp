# Releasing

How a release is made today: by hand, from a Linux machine, in five stages. Nothing here is
automated on GitHub (a proposed workflow is in [ci/](ci/README.md); it has never run).

The repository you work in day to day is **private working history**. What is published is a
fresh single-commit copy of its current tree plus two framework forks. Keep the working
repository and an offline copy of every release: if the public page is ever taken down, the
work is not lost.

## 0. Once: accounts and forks

1. Sign in to the GitHub account that will own the project. In *Settings > Emails* tick
   "Keep my email addresses private" and "Block command line pushes that expose my email".
   The commits here are authored as `tpbj <tpbj@users.noreply.github.com>`; if the account's
   own no-reply address has the newer `<number>+<name>@users.noreply.github.com` form, both
   forms are attributed to the account.
2. Fork the two frameworks in the browser, keeping their names:
   <https://github.com/mstan/psxrecomp> and <https://github.com/RetroPortingToolKit/recomp-ui>.
3. Create an **empty** public repository `poypoy-recomp` (no README, no licence, no
   .gitignore).
4. Give the machine permission to push (an SSH key added under *SSH and GPG keys*, or
   GitHub's `gh auth login`). Never type a password or token into a chat or a file.

## 1. Prepare the tree

```sh
git status --short                      # tracked tree must be clean
scripts/sync_release_config.sh --check
tools/test/gate/gate.sh                 # GATE PASS
POYPOY_CHD=/path/to/copy.chd tools/test/startscreen/all.sh
```

Bump `VERSION` for a new release and commit.

Each framework submodule must sit on its `poypoy` branch at the commit the game repository
records, and every commit on that branch above the upstream base must carry the public
identity:

```sh
git -C psxrecomp log --format='%an <%ae> | %cn <%ce>' 126ec7f2..poypoy | sort -u
git -C recomp-ui log --format='%an <%ae> | %cn <%ce>' 66ac636..poypoy | sort -u
# each must print exactly one line: the public identity, twice
```

## 2. Build and check the packages

```sh
rm -rf ../dist/public ../dist/private
scripts/package_neutral.sh --data /path/to/poypoy.chd --jobs 3     # docs/BUILDING.md
tools/test/packages/verify_packages.sh ../dist                    # then LOOK at its screenshots
```

Then the privacy scan of what will be uploaded. Unpack the three public files first:

```sh
D=$(readlink -f ../dist/public); W=$(mktemp -d)
unzip -q "$D/PoyPoy-windows-x64-portable.zip" -d "$W/zip"
7z x -o"$W/setup" "$D/PoyPoy-windows-x64-setup.exe" >/dev/null
mkdir "$W/app" && ( cd "$W/app" && "$D/PoyPoy-linux-x86_64.AppImage" --appimage-extract >/dev/null )
tools/test/packages/privacy_scan.py --user "$USER" "$W"
```

Every total must be 0 (no user name, no home path, no host name, no game data, no save
file), with one known exception: `local-email 1` in the AppImage, which is a test string in
Python's own `imaplib.py` inside the bundled helper tools. (The complete save is compiled into the program, so no save *file*
is expected in a package.) The private packages are never scanned for upload because they
are never uploaded.

## 3. Make the publish export

```sh
scripts/make_publish_export.sh          # writes ../publish/poypoy-recomp, one commit, branch main
tools/test/packages/privacy_scan.py --user "$USER" \
    --allow-save '*/completion/*.mcd' ../publish/poypoy-recomp
git -C psxrecomp log -p --format=fuller 126ec7f2..poypoy | tools/test/packages/privacy_scan.py --user "$USER" -
git -C recomp-ui log -p --format=fuller 66ac636..poypoy  | tools/test/packages/privacy_scan.py --user "$USER" -
```

The export contains exactly the tracked files of the working tree, authored by the public
identity, with the two submodules recorded at their `poypoy` commits. The only save files in
it are the six under `completion/`, written by the game during the automated play-through.

The strongest check that a stranger can build it: clone the export into an empty folder,
fetch the submodules, run the two build commands of [BUILDING.md](BUILDING.md), run the gate
on the result. Before the forks exist online, git can be told to take them from the local
checkouts:

```sh
git clone ../publish/poypoy-recomp /some/empty/place/poypoy-recomp && cd /some/empty/place/poypoy-recomp
M=/absolute/path/to/working/poypoy-recomp/.git/modules
git -c protocol.file.allow=always \
    -c url.$M/psxrecomp.insteadOf=https://github.com/tpbj/psxrecomp.git \
    -c url.$M/recomp-ui.insteadOf=https://github.com/tpbj/recomp-ui.git \
    submodule update --init --recursive
./scripts/build.sh
POYPOY_DISC=/path/to/poypoy.cue tools/test/gate/gate.sh
```

## 4. Push

Forks first, so the game repository never points at a commit that exists nowhere. Push
**only the branch `poypoy`**: other local branches of the submodules hold work that is not
meant for publication.

```sh
git -C psxrecomp push git@github.com:tpbj/psxrecomp.git poypoy:poypoy
git -C recomp-ui push git@github.com:tpbj/recomp-ui.git poypoy:poypoy

cd ../publish/poypoy-recomp
git remote add origin git@github.com:tpbj/poypoy-recomp.git
git push -u origin main
```

Check on GitHub that the two submodule links on the repository's front page open the forks
at the right commits, and that a fresh `git clone --recursive` of the public URL works.

For a later release, run `make_publish_export.sh` again and either force-push the new single
commit (`git push --force origin main`; simplest, history stays one commit) or copy the new
tree over a clone of the public repository and commit normally (keeps public history).

## 5. Create the release

On GitHub: *Releases > Draft a new release*, tag `v0.1.0` (create on publish), target `main`,
title "Poy Poy 0.1.0". Attach **exactly these six files** from `../dist/public/`:

```
PoyPoy-windows-x64-setup.exe          PoyPoy-windows-x64-setup.exe.sha256
PoyPoy-windows-x64-portable.zip       PoyPoy-windows-x64-portable.zip.sha256
PoyPoy-linux-x86_64.AppImage          PoyPoy-linux-x86_64.AppImage.sha256
```

Never anything from `dist/private/`. Save as a **draft**, download the files from the draft
on a real Windows PC and a real Linux desktop, try them, and only then press *Publish*. The
README's download links (`releases/latest/download/<name>`) start working at that moment:
they need a published, non-prerelease release and file names that never change, which is why
the public files carry no version number.

With GitHub's command-line tool the same step is
`gh release create v0.1.0 --draft --title "Poy Poy 0.1.0" --notes-file NOTES.md ../dist/public/PoyPoy-*`
(from inside the published repository).

## Signing: the facts

The Windows files are not signed.

- Unsigned: SmartScreen shows "Windows protected your PC" on first run; the player clicks
  *More info > Run anyway*. Where Windows 11 Smart App Control is switched on, an unsigned
  program is blocked with no way round it.
- A signature does not remove the warning at once: reputation builds over time for every
  kind of certificate.
- Every signing option costs money or needs an organisation, and every one verifies the
  applicant's legal identity and shows a publisher name in the Windows dialog. That
  conflicts with publishing without personal information. (Figures read in late 2026, not
  re-checked: a managed signing service at about 10 US dollars a month in some countries; a
  certificate from a certificate authority from about 150 dollars a year, key on a hardware
  token; free signing for open-source projects through a foundation, eligibility unknown.)
- The Linux AppImage is not signed either; nothing on Linux asks for it.

## Listing on the toolkit's site

The Retro Porting Toolkit site has a Games catalogue fed by a form ("Submit a recomp") or by
its Discord bot. It needs only the public repository URL; name, description and pictures are
taken from the README (up to four GitHub-hosted pictures, the first becomes the cover;
pictures added later are not picked up automatically). The entry appears within minutes and
is reviewed afterwards; the repository owner can edit it after signing in with GitHub. Its
rules: no private information, no game data, describe what exists. Do this only after the
release is published and tried, because the same repository cannot be submitted twice.
(Read from the site's guide in late 2026; not submitted.)

## Xbox

There is no Xbox download and none is planned for this release. Stated honestly for anyone
asking:

- **Streaming from a PC works in principle today** (the game runs on the PC, the Xbox shows
  it and passes controllers back): Microsoft's Wireless Display app, or Moonlight with
  Sunshine. Neither has been tried with this game.
- **A web page in the Xbox's browser** would need the browser build (a prototype exists on a
  private branch) and a way to give the page the game data, which the Xbox browser cannot
  read from local or USB storage.
- **A package installed in Developer Mode** would need a new Xbox port and costs every
  player a developer account and a console mode switch.
- **The Store** is not possible for a project of this kind.

## Copyright position, once and plainly

The translated program in `generated/` is derived from Konami's game. A rights holder can
ask GitHub to take the repository and its releases down. The project keeps the risk small by
shipping no game data, staying free of charge, and saying what it is; it cannot make the
risk zero. Passing the game data file to other people is distribution of the game and is not
something this project does or documents.
