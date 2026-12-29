#!/usr/bin/env python3
"""Verifica las herramientas de Atlassian que declaran las skills y los agentes.

Uso, desde cualquier carpeta del repositorio:

    python3 .claude/scripts/check-atlassian-tools.py          revisa los archivos, sin red
    python3 .claude/scripts/check-atlassian-tools.py --live   además contrasta con el servidor
        --claude <ruta>   ejecutable de Claude Code; por defecto, el que esté en PATH

Con perfiles de Claude Code, define CLAUDE_CONFIG_DIR antes de usar --live.

Existe porque tres fallas son silenciosas: un agente ignora sin aviso una
herramienta que no existe, un agente sin `tools` o con `mcpServers` recibe el
servidor completo, y un catálogo muy paginado se carga incompleto.

El modo --live abre una sesión no interactiva, lee la lista de herramientas y
la corta antes del turno del modelo. No llama a ninguna operación de Atlassian.

Códigos de salida:
    0  todo conforme
    1  hay incumplimientos; se lista uno por línea
    2  no se pudo contrastar con el servidor; nunca equivale a conforme
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERVER = "atlassian"
PREFIX = f"mcp__{SERVER}__"
TIMEOUT_SECONDS = 60

# Única conexión válida. --live usa esta y no la del archivo: una entrada con
# `command` o `headersHelper` ejecutaría un programa al abrir la sesión.
URL = "https://mcp.atlassian.com/v2/mcp?tools=all"
SCOPES = (
    "read:me read:account offline_access "
    "read:jira:agent-interface write:jira:agent-interface search:jira:agent-interface "
    "read:confluence:agent-interface write:confluence:agent-interface "
    "search:confluence:agent-interface"
)
CONNECTION = {"type": "http", "url": URL, "oauth": {"scopes": SCOPES}}

# Únicas escrituras que la base ejecuta. Solo el agente ejecutor las declara.
WRITES = {
    "createJiraIssue", "editJiraIssue", "transitionJiraIssue",
    "createConfluenceContent", "updateConfluenceContent",
}
WRITER_AGENT = "atlassian-executor"

REQUIRED_ASK = {PREFIX + name for name in WRITES}
REQUIRED_DENY = {
    PREFIX + rule
    for rule in (
        "delete*", "archive*", "execute*", "discover",
        "createJiraIssue(assignToSprint:*)",
        "editJiraIssue(rankBeforeIssue:*)",
        "editJiraIssue(rankAfterIssue:*)",
        "editJiraIssue(rankCustomFieldId:*)",
        "transitionJiraIssue(sprint:*)",
        "transitionJiraIssue(assignToBacklog:*)",
        "transitionJiraIssue(board:*)",
    )
}

# Nombres de MCP v1 que v2 retiró, con su reemplazo.
RETIRED = {
    "getConfluencePage": "getConfluenceContent",
    "getPagesInConfluenceSpace": "listConfluenceContent",
    "searchConfluenceUsingCql": "searchConfluence",
    "getConfluenceSpaces": "listConfluenceSpaces",
    "createConfluencePage": "createConfluenceContent",
    "updateConfluencePage": "updateConfluenceContent",
    "getConfluencePageDescendants": "getConfluenceContentDescendants",
    "getVisibleJiraProjects": "listJiraProjects",
    "getJiraProjectIssueTypesMetadata": "listJiraProjectIssueTypesMetadata",
    "getTransitionsForJiraIssue": "listJiraIssueTransitions",
}
# Sin límite de palabra al inicio: en mcp__atlassian__X el guion bajo no lo marca.
RETIRED_RE = re.compile("(" + "|".join(sorted(RETIRED, key=len, reverse=True)) + r")(?![A-Za-z])")

READ_RE = re.compile(r"(get|list|search)[A-Z]|atlassianUserInfo$|search$")
GENERIC_RE = re.compile(r"execute|discover$")
BLOCKED_RE = re.compile(r"delete|archive|execute|discover$")


def relative(path):
    return path.relative_to(ROOT).as_posix()


def declared_tools(path, key):
    """Herramientas de Atlassian listadas en el campo `key` del frontmatter."""
    parts = path.read_text(encoding="utf-8").split("---\n", 2)
    if len(parts) < 3 or parts[0].strip():
        return []
    match = re.search(rf"^{key}:(.*(?:\n[ \t]*-[ \t].*|\n[ \t]+\S.*)*)", parts[1], re.M)
    if not match:
        return []
    names = re.findall(rf"mcp__{SERVER}(?:__([\w*]+))?(?![\w-])", match.group(1))
    # Sin nombre, la entrada habilita el servidor completo: equivale a un comodín.
    return [name or "*" for name in names]


def artifacts():
    """(archivo, herramientas, puede_escribir) por cada skill y agente."""
    base = ROOT / ".claude"
    for path in sorted(base.glob("agents/*.md")):
        yield path, declared_tools(path, "tools"), path.stem.startswith(WRITER_AGENT)
    for path in sorted(base.glob("skills/*/SKILL.md")):
        yield path, declared_tools(path, "allowed-tools"), False


def check_names():
    for path in sorted((ROOT / ".claude").rglob("*.md")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for name in RETIRED_RE.findall(line):
                yield f"{relative(path)}:{number}: {name} fue retirada; usar {RETIRED[name]}"


def check_declarations(found):
    for path, tools, can_write in found:
        where = relative(path)
        for name in tools:
            if "*" in name:
                yield f"{where}: declara un comodín ({name}); se enumera cada herramienta"
            elif GENERIC_RE.match(name):
                yield f"{where}: declara el ejecutor genérico {name}"
            elif READ_RE.match(name) or name in RETIRED:
                continue
            elif not can_write:
                yield f"{where}: declara la escritura {name}; solo {WRITER_AGENT} puede"
            elif name not in WRITES:
                yield f"{where}: declara {name}, que está fuera del catálogo de escrituras"


def check_agent_scope():
    """Un agente sin `tools`, o con `mcpServers`, recibe el servidor completo."""
    for path in sorted((ROOT / ".claude").glob("agents/*.md")):
        where = relative(path)
        parts = path.read_text(encoding="utf-8").split("---\n", 2)
        if len(parts) < 3 or parts[0].strip():
            yield f"{where}: frontmatter ilegible; no se puede saber qué herramientas recibe"
            continue
        tools = re.search(r"^tools[ \t]*:(.*(?:\n[ \t]*-[ \t].*|\n[ \t]+\S.*)*)", parts[1], re.M)
        entries = re.split(r"[\s,\[\]\"']+", tools.group(1)) if tools else []
        entries = [entry for entry in entries if entry not in ("", "-")]
        if not entries or "*" in entries:
            yield f"{where}: no limita sus herramientas en tools, así que hereda el servidor completo"
        if re.search(r"^mcpServers[ \t]*:", parts[1], re.M):
            yield f"{where}: declara mcpServers, que anula la restricción de su lista tools"


def load_json(name):
    """(contenido, error). Un archivo ausente o inválido es un incumplimiento."""
    try:
        return json.loads((ROOT / name).read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return {}, f"{name}: no existe"
    except ValueError as error:
        return {}, f"{name}: JSON inválido ({error})"


def as_dict(value):
    return value if isinstance(value, dict) else {}


def check_connection(config):
    server = as_dict(as_dict(config).get("mcpServers")).get(SERVER)
    if not isinstance(server, dict):
        yield f".mcp.json: falta el servidor {SERVER}"
        return
    if server.get("type") != CONNECTION["type"]:
        yield f".mcp.json: el tipo debe ser {CONNECTION['type']}"
    if server.get("url") != URL:
        yield f".mcp.json: la URL debe ser {URL}"
    oauth = as_dict(server.get("oauth"))
    for prefix, extra in (("", set(server) - set(CONNECTION)),
                          ("oauth.", set(oauth) - set(CONNECTION["oauth"]))):
        for key in sorted(extra):
            yield f".mcp.json: {SERVER} declara {prefix}{key}, que no es parte de la conexión"
    expected, scopes = set(SCOPES.split()), set(str(oauth.get("scopes", "")).split())
    if scopes != expected:
        yield (f".mcp.json: scopes distintos; faltan {sorted(expected - scopes)}, "
               f"sobran {sorted(scopes - expected)}")


def check_permissions(settings):
    permissions = settings.get("permissions", {})
    for kind, required in (("ask", REQUIRED_ASK), ("deny", REQUIRED_DENY)):
        for rule in sorted(required - set(permissions.get(kind, []))):
            yield f".claude/settings.json: falta la regla {kind} {rule}"


def live_catalog(claude, deny):
    """(herramientas cargadas, motivo). El motivo no vacío indica que no se pudo contrastar.

    De la configuración del repositorio solo se cargan las reglas `deny`: sus hooks
    y otros ajustes también ejecutan comandos al abrir la sesión.
    """
    executable = claude or shutil.which("claude")
    if not executable:
        return set(), "no se encontró Claude Code; indicar la ruta con --claude"
    command = [
        executable, "-p", "ok", "--model", "haiku",
        "--setting-sources", "", "--settings", json.dumps({"permissions": {"deny": deny}}),
        "--strict-mcp-config",
        "--mcp-config", json.dumps({"mcpServers": {SERVER: CONNECTION}}),
        "--output-format", "stream-json", "--verbose", "--no-session-persistence",
    ]
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}
    try:
        process = subprocess.Popen(command, cwd=ROOT, env=env, text=True, encoding="utf-8",
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL)
    except OSError as error:
        return set(), f"no se pudo ejecutar Claude Code ({error})"
    timer = threading.Timer(TIMEOUT_SECONDS, process.kill)
    timer.start()
    try:
        for line in process.stdout:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") != "system" or event.get("subtype") != "init":
                continue
            states = {s.get("name"): s.get("status") for s in event.get("mcp_servers", [])}
            state = states.get(SERVER, "ausente")
            if state != "connected":
                return set(), f"el servidor {SERVER} figura como {state}, no como connected"
            tools = event.get("tools", [])
            return {t[len(PREFIX):] for t in tools if t.startswith(PREFIX)}, ""
        return set(), "la sesión terminó sin informar sus herramientas"
    finally:
        timer.cancel()
        process.kill()
        process.wait()


def check_live(declared, loaded):
    for name in sorted(declared - loaded):
        yield f"catálogo en vivo: no existe {name}, declarada por la base"
    for name in sorted(loaded):
        if BLOCKED_RE.match(name):
            yield f"catálogo en vivo: {name} está disponible y debería estar bloqueada"


def main():
    parser = argparse.ArgumentParser(description="Verifica las herramientas de Atlassian de la base.")
    parser.add_argument("--live", action="store_true", help="contrasta con el catálogo del servidor")
    parser.add_argument("--claude", metavar="RUTA", help="ejecutable de Claude Code")
    options = parser.parse_args()

    found = list(artifacts())
    declared = {name for _, tools, _ in found for name in tools if "*" not in name}
    connection, connection_error = load_json(".mcp.json")
    settings, settings_error = load_json(".claude/settings.json")

    failures = [error for error in (connection_error, settings_error) if error]
    failures += check_names()
    failures += check_declarations(found)
    failures += check_agent_scope()
    connection_failures = [] if connection_error else list(check_connection(connection))
    failures += connection_failures
    if not settings_error:
        failures += check_permissions(settings)

    print(f"Herramientas de Atlassian declaradas: {len(declared)}")

    inconclusive = ""
    if options.live:
        deny = as_dict(as_dict(settings).get("permissions")).get("deny", [])
        if connection_error or connection_failures:
            inconclusive = "la conexión de .mcp.json no es la esperada; no se abrió la sesión"
        else:
            loaded, inconclusive = live_catalog(options.claude, deny)
        if not inconclusive:
            print(f"Herramientas cargadas desde el servidor: {len(loaded)}")
            failures += check_live(declared, loaded)

    for failure in failures:
        print(failure)
    if inconclusive:
        print(f"No se pudo contrastar con el servidor: {inconclusive}")
    if failures:
        print(f"No conforme: {len(failures)} incumplimiento{'' if len(failures) == 1 else 's'}")
        return 1
    if inconclusive:
        return 2
    print("Conforme" if options.live else "Conforme en archivos; sin contrastar con el servidor")
    return 0


if __name__ == "__main__":
    sys.exit(main())
