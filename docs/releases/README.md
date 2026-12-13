# Publishing Aula Asrama ITS

The [1.0.0 release notes](v1.0.0.md) are the Markdown used for the first release. The tag points to the release commit on `codex/release-1.0.0`. For future releases, start from a branch that includes the [tag workflow](../../.github/workflows/desktop.yml).

## Build and attach packages automatically

1. Choose an unused version. Run `npm version 1.0.1 --no-git-tag-version`, substituting your version.
2. Write `docs/releases/v1.0.1.md`. Commit the notes, `package.json`, and `package-lock.json` together with the changes you want to ship.
3. Run `git tag v1.0.1` and `git push origin v1.0.1`. The tag must match the package version with a leading `v`.
4. Check [Desktop builds](https://github.com/ArtanisPlays/grafkomfinalpraktikum/actions/workflows/desktop.yml). The four builds run the site tests and package the app. The final job attaches five installers or archives and `SHA256SUMS.txt` to a draft.
5. Open [Releases](https://github.com/ArtanisPlays/grafkomfinalpraktikum/releases), edit the draft, verify the version and assets, and click **Publish release**. The CLI equivalent is `gh release edit v1.0.1 --draft=false --latest`.

## Attach files manually

If a draft is missing files, download each successful job's artifact from the same tag's Actions run. Extract the outer GitHub ZIPs. Keep the Linux tar.gz intact.

On the release edit page, drag the Windows EXE, both macOS DMGs, Linux AppImage, Linux tar.gz, and checksum file into the attachments area. Wait for all uploads to finish before saving. GitHub adds source archives automatically.

Alternatively, place the five packages in an empty `installers/` folder under the repository root. Run these commands in Bash on Linux, changing the version to your tag. Skip the creation step if the draft exists.

```bash
tag=v1.0.1
gh release create "$tag" --draft --verify-tag --title "Aula Asrama ITS ${tag#v}" --notes-file "docs/releases/$tag.md"
(cd installers && sha256sum Aula-* > SHA256SUMS.txt)
gh release upload "$tag" installers/Aula-* installers/SHA256SUMS.txt
gh release view "$tag" --json assets --jq '.assets[].name'
```

Upload only missing files if the draft already has attachments. Avoid replacing published binaries. Ship fixes under a new version.
