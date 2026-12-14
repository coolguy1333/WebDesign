# Notes for Claude

## CI runs on the owner's homelab runner, not on GitHub-hosted runners

The owner wants **everything** that can run on the homelab runner to run there, release builds included.
Don't add or bring back jobs on GitHub-hosted runners (`ubuntu-*`, `windows-*`, `macos-*`).

- Every job: `runs-on: ${{ github.event.pull_request.head.repo.fork && 'ubuntu-latest' || fromJSON('["self-hosted","homelab"]') }}`
  (PRs from forks fall back to GitHub's runner so outside code never runs in the homelab; use the job's
  old label, e.g. `windows-latest`, as the fallback).
- The runner is CT 220 (`gh-runner`) on the Proxmox host HELP: Debian 13, internet-only firewall. It behaves
  like `ubuntu-latest`: passwordless `sudo`/`apt-get`, Docker, `gh`, `jq`, `shellcheck`, Playwright's browser
  libraries, and `actions/setup-node`, `actions/setup-python` (3.11–3.13, from the runner's tool cache) and
  `astral-sh/setup-uv` all work.
- **Windows builds** (e.g. PyInstaller `.exe`): `wine-run '<commands>'` runs them under Wine with Windows
  CPython 3.12: `winpython -m pip install …`, `winpyinstaller …`, `xwine some.exe` (virtual display). Use
  `shell: bash` for that step.
- **Another distro or an older glibc**: `in-container ubuntu:22.04 '<commands>'` runs them in a throwaway
  container with the checkout at `/src` and gives the files back to the runner user afterwards.
- Jobs from all repos share one machine and the runner keeps its workspace between jobs: don't hard-code
  ports or container names another repo might use (derive them from `$RUNNER_SLOT` if needed), use
  `$RUNNER_TEMP` instead of fixed `/tmp` paths, and leave nothing root-owned in the workspace.
- Each repo gets its runner automatically (new repos get one within an hour; archived repos lose theirs).
