# Development guide

## Branches
| Branch | Holds |
|---|---|
| `main` | everything |
| `ubuntu_main` / `windows_main` / `android_main` / `ios_main` | only `1-linux` / `2-windows` / `3-android` / `4-ios` |

`0-service`, `project-context` and `AGENTS.md` exist only on `main`.

Change and commit on `main`, then copy the folder across. Do not merge `main` into a platform branch.
```bash
git checkout ubuntu_main
git checkout main -- 1-linux
git commit -m "Describe the change"
git checkout main
```
`git checkout main -- folder` does not remove files deleted on `main`; delete those with `git rm`.

## Web screens
Edit `2-windows/www`, then:
```bash
cp 2-windows/www/* 3-android/www/ && cp 2-windows/www/* 4-ios/www/
```

## Run and check
- Ubuntu: `/usr/bin/python3 1-linux/calendar_widget.py` (needs `python3-gi`). Single instance: quit the running one first.
- Test with a temporary `HOME` so real data is not touched.
- Web: open `2-windows/www/index.html` in Chrome.
- Syntax: `node --check <file.js>`, `python3 -m py_compile <file.py>` (then remove `__pycache__`).
- Server: `cd 0-service && npm install && npx wrangler dev`. `GOOGLE_AUTH_URL`, `GOOGLE_TOKEN_URL`,
  `GOOGLE_API_URL` can point to a fake Google for tests.
- Build steps for Windows, Android and iOS are in each folder's README.
- There is **no automated test suite** in the repo. Earlier checks were temporary scripts and were not kept.
