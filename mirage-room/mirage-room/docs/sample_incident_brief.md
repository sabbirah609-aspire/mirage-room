# mirage-room incident brief

Generated: 2026-12-27T17:11:44+00:00

## Summary

- Severity (heuristic): **HIGH - a canary token was sent back to the decoy**
- Window: 2026-12-27T17:11:44.405+00:00 to 2026-12-27T17:11:44.439+00:00
- Requests: 4
- Sessions: 2
- Canary replays: 1

## Techniques (ATT&CK-style, heuristic)

| ID | Name | Hits |
|---|---|---|
| T1552.001 | Unsecured Credentials: Credentials In Files | 2 |
| T1078 | Valid Accounts (canary replay) | 1 |
| T1190 | Exploit Public-Facing Application | 1 |
| T1595 | Active Scanning | 1 |

## Canary replays

- 2026-12-27T17:11:44.428+00:00: session `b6e7c8902cce` sent a token issued to `b6e7c8902cce`

## Sessions

### Session `b6e7c8902cce`

- User-Agent: curl/8.5.0
- Requests: 3
- Patterns: none

| Time (UTC) | Method | Path | Status | Tags |
|---|---|---|---|---|
| 17:11:44.405 | GET | /robots.txt | 200 | - |
| 17:11:44.418 | GET | /api/v1/keys-decoy | 200 | T1552.001 |
| 17:11:44.428 | GET | /admin-backup | 200 | T1078, T1552.001 |

### Session `caba238aa3b5`

- User-Agent: gobuster/3
- Requests: 1
- Patterns: sql-injection

| Time (UTC) | Method | Path | Status | Tags |
|---|---|---|---|---|
| 17:11:44.439 | GET | /search | 404 | T1190, T1595 |

## Suggested defensive actions

1. Check real systems' logs for the same paths and time window.
2. Confirm no real .env, backup or .git files are web-accessible.
3. Apply rate limiting and MFA to real login endpoints.
4. If this decoy was reached unexpectedly, review lab network exposure.

## Limits of this brief

- It does not identify or locate anyone, and must not be used for attribution.
- Tags come from simple patterns and can be wrong in both directions.
- A session is a keyed hash of address and User-Agent, not a person.
