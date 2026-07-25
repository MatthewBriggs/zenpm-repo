# Matt's KOReader Repo

A [ZenPM](https://github.com/xZenLabs/zen-pm) package repository for my KOReader
plugins, so ZenPM can install and keep them updated alongside everything else it
manages.

## Adding this repo

In ZenPM: **Sources → Add repository**, then enter:

```
https://matthewbriggs.github.io/zenpm-repo/
```

Or from a shell on the device:

```sh
zenpm repo add MattRepo https://matthewbriggs.github.io/zenpm-repo/
zenpm repo refresh
```

ZenPM will report this repo as **`warn-unsigned`**. That's expected — only the
official ZenLabs repo is signed with their key, and ZenPM records the signature
state as a trust label rather than refusing unsigned repos. Add it only if you
trust me; the packages point at my public GitHub releases, which you can read
before installing.

## Packages

| Package | Description |
|---|---|
| [Fetcher](https://github.com/MatthewBriggs/fetcher.koplugin) | One-tap sync: KOReader OTA updates, OPDS book downloads, plugin, patch and font updates, and self-update |

## Why this repo exists

Fetcher hands its plugin and patch updates to ZenPM when ZenPM is installed, so
that two package managers aren't fighting over the same plugin directory. But
that means Fetcher stops running its own update path — including the one that
updates *itself*. Listing Fetcher here closes the loop: ZenPM knows about
Fetcher, so Fetcher's delegated sync keeps Fetcher current too.

## How it's maintained

`manifest.json` is generated from the `packages/*.meta` files:

```sh
python3 update-manifest.py
```

Each `.meta` is a small `key=value` file in the same shape the ZenLabs repo
uses, so an entry here can be lifted straight into a PR there. The generator
fills in `version`, `size` and `published_at` from the package's latest GitHub
release, so a new release needs no edit here.

In fact ZenPM resolves the latest GitHub release *itself* when deciding whether
an update is available, so a stale `version` in the manifest doesn't break
update detection — it only affects what the listing shows before install.

### Two things worth knowing if you copy this

- `size`, `stars` and `version` must be JSON **strings**, not numbers. ZenPM's
  Go structs type them as `string`, and a number makes the whole manifest fail
  to parse — the repo then appears empty with no error shown in the UI.
- `category` must be one of `utility`, `games`, `productivity`, `media`,
  `theme`, `patches`, `fonts`.

## License

The repo metadata here is [MIT](LICENSE). Each listed package carries its own
license in its own repository.
