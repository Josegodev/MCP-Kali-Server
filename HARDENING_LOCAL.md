# HARDENING_LOCAL

Este documento describe el modo `SAFE_LAB` para levantar el servidor API de Kali
como laboratorio defensivo local, sin exponer SSH ni reverse shells.

## Punto de arranque

- Servidor API local: `kali-server/kali_server.py`.
- Servidor MCP: `mcp-server/mcp_server.py`. No es necesario para `SAFE_LAB` y no
  debe arrancarse si el objetivo es solo validar el servidor API local.
- Puerto por defecto: `5000`, definido por `API_PORT` o por `--port`.
- Host normal: `API_HOST` si existe; si no, `0.0.0.0`.
- Host en `SAFE_LAB=true`: siempre `127.0.0.1`.

Ejemplo de arranque manual:

```bash
cd /home/jose-gonzalez-oliva/IA/mcp_lab/MCP-Kali-Server/kali-server
SAFE_LAB=true python kali_server.py --port 5000
```

## Riesgos detectados

- `kali_server.py` arrancaba Flask en `0.0.0.0`, exponiendo la API en interfaces
  de red no locales.
- Las rutas `/api/ssh/*` podian abrir sesiones SSH interactivas.
- Las rutas `/api/reverse-shell/*` podian abrir listeners y generar payloads de
  reverse shell.
- Las rutas `/api/target/*` dependian de sesiones de reverse shell para transferir
  archivos.
- `/api/command` ejecuta comandos con `shell=True`; por eso los metacaracteres de
  shell son un riesgo de inyeccion de comandos.
- Algunos timeouts llegaban a varios minutos; en laboratorio seguro se limitan a
  un maximo de 30 segundos.

## Comportamiento de SAFE_LAB

Con `SAFE_LAB=true`:

- El bind del servidor se fuerza a `127.0.0.1`.
- `COMMAND_TIMEOUT` y timeouts de herramientas pasan a tener maximo de 30 segundos.
- Se bloquean rutas con estos prefijos:
  - `/api/ssh`
  - `/api/reverse-shell`
  - `/api/target`
- Se bloquean comandos interactivos como `bash`, `sh`, `python`, `ssh`, `nc`,
  `netcat`, `telnet`, `pwncat` y `msfconsole`.
- Se bloquean comandos con estos metacaracteres de shell:
  - `;`
  - `&&`
  - `||`
  - `|`
  - `` ` ``
  - `$(`
  - `>`
  - `<`

## Validacion sin arrancar servidor

Estos comandos solo importan configuracion y no levantan el servidor:

```bash
cd /home/jose-gonzalez-oliva/IA/mcp_lab/MCP-Kali-Server
SAFE_LAB=true PYTHONPATH=kali-server python - <<'PY'
from core.config import SAFE_LAB, API_HOST, COMMAND_TIMEOUT
from core.tool_config import get_tool_timeout
from core.command_executor import CommandExecutor, execute_command

print("SAFE_LAB=", SAFE_LAB)
print("API_HOST=", API_HOST)
print("COMMAND_TIMEOUT=", COMMAND_TIMEOUT)
print("nmap timeout=", get_tool_timeout("nmap"))
print("executor timeout=", CommandExecutor("echo ok", timeout=300).timeout)
print(execute_command("echo ok; id"))
print(execute_command("bash"))
PY
```

Resultado esperado:

- `SAFE_LAB= True`
- `API_HOST= 127.0.0.1`
- Los timeouts impresos son `30` o menos.
- Los comandos con `;` o comandos interactivos devuelven `blocked: True`.

## Validacion con servidor arrancado manualmente

Arranque manual:

```bash
cd /home/jose-gonzalez-oliva/IA/mcp_lab/MCP-Kali-Server/kali-server
SAFE_LAB=true python kali_server.py --port 5000
```

En otra terminal:

```bash
curl -s http://127.0.0.1:5000/health
curl -s -X POST http://127.0.0.1:5000/api/ssh/session/start -H 'Content-Type: application/json' -d '{"target":"127.0.0.1","username":"kali"}'
curl -s -X POST http://127.0.0.1:5000/api/reverse-shell/listener/start -H 'Content-Type: application/json' -d '{"port":4444}'
curl -s -X POST http://127.0.0.1:5000/api/command -H 'Content-Type: application/json' -d '{"command":"echo ok; id"}'
```

Resultado esperado:

- `/health` responde con `"safe_lab": true`.
- Las rutas SSH y reverse shell responden `403` con `blocked: true`.
- El comando con `;` responde con `blocked: true`.

## Comprobacion de puertos

Con el servidor arrancado manualmente:

```bash
ss -tulpn | grep ':5000'
```

Resultado esperado en `SAFE_LAB=true`:

```text
127.0.0.1:5000
```

No debe aparecer:

```text
0.0.0.0:5000
```

## Dudas pendientes

`SAFE_LAB` bloquea SSH, reverse shells, comandos interactivos, metacaracteres de
shell y timeouts largos. No convierte automaticamente cada herramienta de Kali en
una herramienta segura; si se quiere un laboratorio aun mas restrictivo, el
siguiente cambio deberia ser una lista explicita de herramientas permitidas.
