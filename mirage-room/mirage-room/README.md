# mirage-room

A small, **defensive** deception workspace: fake admin backups, fake keys and fake
config files, all seeded with harmless canary tokens. It records *how* a client
behaves, tags that behaviour ATT&CK-style, and writes a Markdown incident brief.

It is a learning and portfolio project for **localhost or an isolated lab**.
It is not a production honeypot and not an offensive tool.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest -q
mirage-room serve                                   # http://127.0.0.1:8080
```

In a second terminal:

```bash
curl http://127.0.0.1:8080/robots.txt
curl http://127.0.0.1:8080/api/v1/keys-decoy
curl http://127.0.0.1:8080/.env
mirage-room report -o incident-brief.md
```

Copy a `CANARY-NOT-A-SECRET-...` value into an `Authorization` header and run the
report again: the replay is flagged.

### Docker

```bash
docker compose up --build
docker compose exec mirage mirage-room report
```

### Optional local AI persona

```bash
MIRAGE_LLM_URL=http://ollama:11434 docker compose --profile llm up --build -d
docker compose exec ollama ollama pull llama3.2:1b
docker compose restart mirage
```

Without a model, or if it fails, built-in rules are used. The model only writes one
cosmetic sentence per resource type. It never sees request data, and its output is
length- and character-checked.

## Decoys

| Route | Pretends to be |
|---|---|
| `/` , `POST /login` | Sign-in page that always refuses |
| `/admin-backup` | Backup listing and a fake SQL dump |
| `/api/v1/keys-decoy` | API key store |
| `/.env`, `/config.yaml`, `/wp-config.php.bak` | Leaked config files |
| `/.git/config` | Exposed repository metadata |

## How it works

```
request -> lab-only + Host check -> rate limit -> size cap
        -> decoy + persona -> redacted JSONL event -> offline report
```

## What is (and is not) logged

| Stored | Not stored |
|---|---|
| Time, method, redacted path, status | IP addresses |
| Header names; redacted User-Agent, Accept, Content-Type | Cookie and Authorization values |
| Parameter names, body size, pattern labels | Parameter values, request bodies, passwords |
| Keyed session hash, timing, canary tokens we issued | Names, accounts, location |

Redaction is **best effort**: a name typed into a URL path or User-Agent can slip
through. Treat `data/` as sensitive and delete it when you finish.

## Safety guardrails

- Binds to `127.0.0.1` by default; public addresses are always refused.
- A private lab address needs `MIRAGE_LAB_MODE=1`, and its name or IP must be in
  `MIRAGE_ALLOWED_HOSTS`.
- Non-private clients get 403, even if started directly with another server.
- No scanning, callbacks, exploit payloads or hack-back. The only optional outbound
  call goes to a local model server.
- Body cap, rate limit, session cap and log rotation.

A reverse proxy or tunnel makes every visitor look local and **defeats the client
check**. Do not put one in front of this.

## Honeypot reality vs. Hollywood

| Myth | Reality |
|---|---|
| "We traced the hacker to their house." | A source address is often a VPN, Tor exit, NAT gateway or someone else's compromised machine. |
| "The honeytoken reveals who they are." | It shows that a planted value was used. That is a strong alert, not an identity. |
| "Attackers can't tell it's fake." | Low-interaction decoys are easy to fingerprint. This one even labels itself. |
| "Hack them back." | Accessing systems without permission is generally illegal, and may hit an innocent victim. |
| "A honeypot blocks attacks." | It detects and informs. It does not replace patching, MFA or monitoring. |
| "The AI understands the attacker." | Tags here are pattern matches, with false positives and false negatives. |

Attribution needs corroborating evidence and legal authority. Leave it to incident
responders and law enforcement.

## Other limits

- This decoy announces itself as synthetic, which suits demos, not real deception.
- Sessions split if the User-Agent changes, and merge behind shared addresses
  (including Docker's bridge, where clients appear as one gateway).
- Session IDs and token recognition reset on restart.
- Rate-limited requests are not logged, so counts are a lower bound during floods.
- ATT&CK IDs are approximate learning aids.

## Ideas for contributions

More decoys, Sigma-style rule export, a local read-only dashboard.

## License

MIT
