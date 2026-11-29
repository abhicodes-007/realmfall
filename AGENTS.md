# Notes for agents

The README's **Development** section has the commands and a map of the code. This file covers what isn't obvious from either.

## Releasing

Every change a player can notice is a release. Docs, tests and refactors are not.

1. Bump `version` in `package.json` and in both places in `package-lock.json`.
2. Add an entry to the top of `src/changelog.ts` (`tests/changelog.test.ts` fails if it doesn't match `package.json`). Players read it in game: say what they will see, in plain sentences, not what changed in the code.
3. Commit subject: `Realmfall X.Y.Z: <what changed>`, and the same PR title. If `master` moves on and the PR has to take a newer version, bump the files and retitle the PR to match; the release workflow also finds the version in the merge commit, which carries the PR title.
4. Once it's on `master`, which deploys to GitHub Pages, `.github/workflows/release.yml` tags the last commit of the PR that brought in the release commit with `vX.Y.Z` and creates a GitHub release from the changelog notes. Don't do this by hand; if a run fails, re-run it. After releasing it runs the Pages deploy again, which adds the new tag to the archive of playable versions (`scripts/archive.mjs`, served at `/vX.Y.Z/`). Tags are built as they are, so never move or re-create a published tag. Each open PR from this repo is also deployed as a playable beta at `/pr/N/`; put that link in the PR description when asking someone to try it. It only releases the version in `package.json`, so put one release in each PR.

## Pull requests

A PR with a change a player can see (a release, per the section above) shows it, so a reviewer can judge it without checking out the branch:

- **Before and after screenshots** of each screen the change touches, taken the same way: same viewport (1280×800), same `?seed=` and URL parameters, same selections. Take "before" from `master` (a worktree of it, or the previous version under `/vX.Y.Z/`). Look at each one before posting it: in headless Chromium a WebGL view can come out blank or half-loaded.
- **Keep the images off `master`.** Commit them to `pr-images/` in one commit, delete them in the next, and push both together. Then link each image by the first commit's SHA (`https://github.com/<owner>/<repo>/raw/<sha>/pr-images/<name>.webp`) in a before/after table in the description. Pushing both at once matters: with auto-merge on, a PR can merge between two pushes and bring the images with it. Prefer WebP to keep the history small.
- **The beta link.** `.github/workflows/beta.yml` adds the PR's playable beta link (`https://<owner>.github.io/<repo>/pr/N/`) to the end of the description unless the description already has it. It runs within seconds of each push, so when you rewrite the description, read it again first and keep that line. Mention it when you ask someone to try the change.

Docs, test and refactor PRs need none of this.

## Rules the code relies on

- `src/game/` is the simulation and must not touch the DOM. Randomness goes through a seeded `Rng` (`src/game/rng.ts`), never `Math.random`, so `?seed=` and the tests stay reproducible. (`src/render/` and `src/ui/` may use `Math.random` for cosmetic things.)
- Document the editable source for each art asset. Sculpted models (the hero and creatures) are built by Blender scripts in `art/` (one GLB each in `src/assets/`): edit the script, export it as **Model artwork** in the README describes, and commit both. CI rebuilds every script and fails if a committed GLB doesn't match.
- Heroes are saved in localStorage under `realmfall.chars` (`src/ui/save.ts`). Renaming the key loses players' heroes. (Archived old versions get their own saves from a localStorage prefix that `scripts/archive.mjs` adds to their built `index.html`, not from anything in the game.) If you change the shape of `CharSave`, bump `SAVE_VERSION` in `src/game/world.ts` and migrate old saves in `loadChars`.
- The simulation runs at a fixed 20 ticks a second (`World.tick`). `World.run(seconds)` runs it as fast as it can; tests use it to play out the war.

## Testing

- `npm test` takes about a minute; most of it is a 20-minute headless realm war.
- e2e needs `npx playwright install chromium` once (or `PW_CHROMIUM=/path/to/chromium`). Specs drive the game through `window.game` (`game.world`, `game.panels`, `game.controls`). `?autostart&class=<class>&realm=<0-2>&level=<n>` skips the title screen.
- Headless Chromium renders WebGL in software at a frame or two a second, so check frame rates with `?fps` on a real machine, not in tests.
