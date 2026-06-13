# Kali Server Safe Lab Container

This Docker setup runs the Kali API server in `SAFE_LAB=true` mode.

## Start

```bash
docker compose up -d kali-server
```

## Check Health

```bash
curl http://127.0.0.1:5000/health
```

## Stop

```bash
docker compose down
```

## Safety Defaults

- The host port is published only on `127.0.0.1:5000`.
- `SAFE_LAB=true` blocks SSH manager, reverse shell manager, and target shell routes.
- The container binds Flask to `0.0.0.0` internally only so Docker port publishing works.
