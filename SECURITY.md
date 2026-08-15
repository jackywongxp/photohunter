# Security Policy

## Supported Versions

| Version | Supported |
| ------- | --------- |
| 0.1.x   | Yes       |

## Reporting a Vulnerability

If you find a security issue, please **do not** open a public GitHub issue.

Email the maintainer privately with:

- A description of the issue
- Steps to reproduce
- Impact assessment (if known)

We will acknowledge receipt within a few days and work on a fix before public disclosure.

## Privacy Model

Photohunter is designed to run **entirely on your machine**:

- Photos, face embeddings, and thumbnails are processed locally
- User data (jobs, face memory) is stored under `~/.photohunter/` — never committed to this repo
- No cloud APIs or external services are called during normal operation

Do not commit real photo folders, face crops, embeddings, or job databases to the repository.
