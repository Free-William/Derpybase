# Code signing policy

Windows installers for **DERPYBase Studio** and **Derpy Desktop** are signed so Windows (SmartScreen, Smart App Control) can tell they come from this repository.

> Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

Status: applying to the SignPath Foundation open-source program (12 December 2026). Until the certificate is issued, test pre-releases (`desktop-test-*`) are **unsigned**, and their release notes say so.

## Who does what

| Role | Who | What they do |
|---|---|---|
| Project owner, approver | [Will Holz (@Free-William)](https://github.com/Free-William) | Owns the project and this policy; approves every signing request by hand in SignPath; only he can merge to `master`. |
| Committers and reviewers | Will, with Team DERPY's AI agents ([who is Team DERPY](docs/08-who-is-team-derpy.md)) | Agents propose every change as a pull request; other agents review it; Will decides what merges. No agent holds SignPath access. |

Everyone with SignPath or GitHub write access uses multi-factor authentication.

## What gets signed

Only files built from this repository on GitHub-hosted runners, from a commit on `master`, by `.github/workflows/desktop.yml`:

| Release file | Signed |
|---|---|
| `DERPYBase.Studio_<version>_x64-setup.exe`, `.msi` | the installer and `derpybase-studio.exe` |
| `Derpy.Desktop_<version>_x64-setup.exe`, `.msi` | the installer and `derpy-desktop.exe` |

Nothing third-party is signed under this certificate. The installers carry no Python or other third-party binaries: on first run they fetch them the same way the [one-line installer](installer/) does.

## How a release is signed

1. CI builds the unsigned installers from a `master` commit and uploads them as a workflow artifact.
2. CI submits that artifact to SignPath through its GitHub trusted-build integration.
3. Will approves the request in SignPath (manual, every time).
4. CI downloads the signed files, checks their signatures, and attaches them to the GitHub release.

## Privacy

See [PRIVACY.md](PRIVACY.md). The installers show it on their licence page.
