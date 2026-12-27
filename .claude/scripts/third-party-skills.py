#!/usr/bin/env python3
"""Catálogo de skills de terceros de la base.

Uso, desde cualquier carpeta del proyecto:

    python3 .claude/scripts/third-party-skills.py <comando> [opciones]

Para quien mantiene la base:

    measure <repositorio> <commit> [--path <carpeta>] [--license <archivo>] [--output <carpeta>]
              calcula archivos, peso y huella para armar una ficha
    validate  comprueba el catálogo, sus análisis y la configuración

El contenido se descarga solo del repositorio original y del commit exacto. Se lee
de los objetos de Git, sin checkout, y el script nunca ejecuta código de una skill.

Códigos de salida:
    0  hecho, o todo conforme
    1  hay algo que corregir; se lista uno por línea
    2  no se pudo completar, y no quedó ningún cambio
"""
import argparse
import contextlib
import datetime
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = "https"
SCHEMA = 1
SKILL_FILE = "SKILL.md"
IGNORED = ".DS_Store"
COMMAND_ONLY = "user-invocable-only"

NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
REPOSITORY = re.compile(r"https://github\.com/[A-Za-z0-9-]+/(?!\.{1,2}$)[A-Za-z0-9._-]+(?<!\.git)")
COMMIT = re.compile(r"[0-9a-f]{40}")
FINGERPRINT = re.compile(r"[0-9a-f]{64}")
# Un comodín, un rango o `latest` dejarían que el programa cambie sin revisión.
EXACT_VERSION = re.compile(r"\d+(\.\d+)+((-|\+|a|b|rc|\.dev|\.post)[0-9A-Za-z.+-]+)?")
# En npm, `1.2` también es un rango: solo tres números fijan una versión.
NPM_VERSION = re.compile(r"\d+\.\d+\.\d+([-+][0-9A-Za-z.+-]+)?")
# Claude Code los carga como instrucciones o configuración al trabajar en esa carpeta.
LOADED_FILES = re.compile(r"(^|/)(claude(\.local)?\.md$|\.mcp\.json$|\.claude/)", re.I)


class Stop(Exception):
    """Detiene el comando con un mensaje para la persona y un código de salida."""

    def __init__(self, message, code=2):
        super().__init__(message)
        self.code = code


def in_claude(*parts):
    return ROOT.joinpath(".claude", *parts)


def in_state(*parts):
    return in_claude("third-party-skills", *parts)


# --- Descarga -----------------------------------------------------------------

def clone_url(repository):
    return repository


def git(folder, *args, data=None):
    """Ejecuta Git sin la configuración de la persona ni del sistema, y sin pedir credenciales."""
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_") or key in ("GIT_SSL_CAINFO", "GIT_SSL_CAPATH")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL=PROTOCOL,
               GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="", GIT_NO_LAZY_FETCH="1", LC_ALL="C")
    try:
        result = subprocess.run(["git", *args], cwd=folder, env=env, input=data or b"",
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except FileNotFoundError:
        raise Stop("No se encontró Git. Instálalo y vuelve a intentar.")
    if result.returncode:
        lines = result.stderr.decode("utf-8", "replace").split("\n")
        detail = " / ".join(line.strip() for line in lines if line.strip())
        raise Stop("Git respondió: " + "".join(c for c in detail if c.isprintable()))
    return result.stdout


@contextlib.contextmanager
def workspace():
    """Carpeta temporal dentro del proyecto. Se borra siempre al salir."""
    base = in_state(".work")
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as folder:
        yield Path(folder)


def open_store(repository, store):
    git(store.parent, "init", "-q", "--bare", "--template=", str(store))
    for key, value in (
        ("remote.origin.url", clone_url(repository)),
        ("remote.origin.promisor", "true"),
        ("remote.origin.partialclonefilter", "blob:none"),
        ("http.followRedirects", "false"),  # solo la dirección de la ficha
        ("http.lowSpeedLimit", "1000"),
        ("http.lowSpeedTime", "30"),
        ("maintenance.auto", "false"),
        ("gc.auto", "0"),
    ):
        git(store, "config", key, value)
    return store


def find_origin(repository, commit, folder):
    """Etiqueta o rama que publica el commit. GitHub también entrega los de cualquier fork."""
    store = open_store(repository, folder / "history")
    for line in git(store, "ls-remote", "--tags", "origin").decode().splitlines():
        oid, _, ref = line.partition("\t")
        if oid == commit:
            return "etiqueta " + ref[len("refs/tags/"):].replace("^{}", "")
    git(store, "fetch", "-q", "--no-tags", "--filter=tree:0", "origin", "+HEAD:refs/heads/main")
    if commit in git(store, "rev-list", "refs/heads/main").decode().split():
        return "rama principal"
    raise Stop(f"{commit[:7]} no es una etiqueta ni está en la rama principal de {repository}. "
               "Puede venir de un fork.")


def fetch_commit(repository, commit, folder):
    """Trae el commit exacto y la lista de sus archivos, todavía sin contenido."""
    store = open_store(repository, folder / "store")
    try:
        git(store, "fetch", "-q", "--depth", "1", "--no-tags", "--filter=blob:none", "origin", commit)
        if git(store, "cat-file", "-t", commit).strip() != b"commit":
            raise Stop("no es un commit")
    except Stop as error:
        # GitHub pide usuario cuando el repositorio no existe o es privado.
        gone = "terminal prompts disabled" in str(error)
        raise Stop(f"No se pudo descargar {commit[:7]} de {repository}. "
                   + ("El repositorio no existe o dejó de ser público." if gone else str(error)))
    return store


def fetch_files(store, commit, path="", license_file=None):
    """{ruta: (permiso, contenido)} de una carpeta del commit, con su licencia si vive afuera."""
    prefix = path.encode() + b"/" if path else b""
    chosen = {}
    for entry in git(store, "ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if not entry:
            continue
        details, _, name = entry.partition(b"\t")
        if name.startswith(prefix):
            relative = name[len(prefix):]
        elif license_file and name == license_file.encode():
            relative = name
        else:
            continue
        try:
            relative = relative.decode("utf-8")
        except UnicodeDecodeError:
            raise Stop(f"Hay un nombre de archivo que no es UTF-8: {relative!r}")
        mode, _, oid = details.decode().split()
        if mode not in ("100644", "100755"):
            kind = {"120000": "un enlace simbólico", "160000": "un submódulo"}.get(mode, f"de tipo {mode}")
            raise Stop(f"{relative!r} es {kind}. Solo se admiten archivos comunes.")
        if relative.rsplit("/", 1)[-1] == IGNORED:
            continue
        if relative in chosen:
            raise Stop(f"La carpeta ya trae su propio {relative}; no se agrega el de la raíz.")
        chosen[relative] = (mode[-3:], oid)
    if license_file and license_file not in chosen:
        raise Stop(f"No existe {license_file} en la raíz de ese commit.")
    if not set(chosen) - {license_file}:
        raise Stop(f"No existe la carpeta {path or 'pedida'} en ese commit.")
    check_paths(chosen)

    oids = "".join(f"{oid}\n" for oid in sorted({oid for _, oid in chosen.values()})).encode()
    git(store, "-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "--no-tags", "--no-write-fetch-head",
        "--recurse-submodules=no", "--filter=blob:none", "--stdin", "origin", data=oids)
    return {name: (mode, content) for (name, (mode, _)), content
            in zip(chosen.items(), read_blobs(store, [oid for _, oid in chosen.values()]))}


def read_blobs(store, oids):
    data = git(store, "cat-file", "--batch", data="".join(f"{oid}\n" for oid in oids).encode())
    position = 0
    for oid in oids:
        end = data.index(b"\n", position)
        header = data[position:end].decode().split()
        if len(header) != 3 or header[:2] != [oid, "blob"]:
            raise Stop(f"Falta contenido en la descarga: {oid}")
        position = end + 1 + int(header[2]) + 1
        yield data[end + 1:position - 1]


def fetch_skill(repository, commit, path="", license_file=None):
    with workspace() as folder:
        return fetch_files(fetch_commit(repository, commit, folder), commit, path, license_file)


def check_paths(paths):
    """Rechaza rutas que saldrían de la carpeta, engañarían al leerlas o chocarían en macOS."""
    seen = {}
    for path in paths:
        parts = path.split("/")
        if any(part in ("", ".", "..") or part.casefold() == ".git" for part in parts):
            raise Stop(f"Ruta no permitida: {path!r}")
        if "\\" in path or any(unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") for c in path):
            raise Stop(f"Ruta con caracteres no permitidos: {path!r}")
        for size in range(1, len(parts) + 1):
            is_file = size == len(parts)
            prefix = "/".join(parts[:size])
            key = unicodedata.normalize("NFC", unicodedata.normalize("NFC", prefix).casefold())
            if key in seen and (is_file or seen[key] != (prefix, is_file)):
                raise Stop(f"Rutas que chocan al ignorar mayúsculas o acentos: {seen[key][0]!r} y {prefix!r}")
            seen[key] = (prefix, is_file)


# --- Huella -------------------------------------------------------------------

def digests(files):
    """{ruta: (permiso, SHA-256)} a partir del contenido en memoria."""
    return {path: (mode, hashlib.sha256(content).hexdigest()) for path, (mode, content) in files.items()}


def scan(folder):
    """Lo mismo que digests, desde el disco. Un enlace o un archivo especial nunca calza."""
    found = {}

    def fail(error):
        raise error

    for base, folders, names in os.walk(folder, onerror=fail):
        for name in names + [name for name in folders if os.path.islink(os.path.join(base, name))]:
            path = os.path.join(base, name)
            mode = os.lstat(path).st_mode
            relative = os.path.relpath(path, folder)
            if not stat.S_ISREG(mode):
                found[relative] = ("especial", "-")
            elif name != IGNORED:
                content = Path(path).read_bytes()
                found[relative] = ("755" if mode & stat.S_IXUSR else "644", hashlib.sha256(content).hexdigest())
    return found


def manifest(entries):
    ordered = sorted(entries.items(), key=lambda item: item[0].encode())
    return "".join(f"{digest} {mode} {path}\n" for path, (mode, digest) in ordered)


def fingerprint(entries):
    return hashlib.sha256(manifest(entries).encode()).hexdigest()


def write_files(files, folder):
    """Escribe en una carpeta vacía. `xb` impide pisar un archivo o seguir un enlace."""
    for path, (mode, content) in files.items():
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "xb") as file:
            file.write(content)
        target.chmod(int(mode, 8))


# --- Catálogo -----------------------------------------------------------------

def unique_keys(pairs):
    keys = [key for key, _ in pairs]
    repeated = {key for key in keys if keys.count(key) > 1}
    if repeated:
        raise ValueError(f"clave repetida: {', '.join(sorted(repeated))}")
    return dict(pairs)


def load_json(path):
    """Un archivo ausente, ilegible o con claves repetidas detiene el comando."""
    name = path.relative_to(ROOT).as_posix()
    try:
        content = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    except FileNotFoundError:
        raise Stop(f"{name}: no existe", 1)
    except ValueError as error:
        raise Stop(f"{name}: JSON inválido ({error})", 1)
    if not isinstance(content, dict):
        raise Stop(f"{name}: debe ser un objeto JSON", 1)
    return content


def load_catalog():
    catalog = load_json(in_state("catalog.json"))
    schema = catalog.get("schema")
    if type(schema) is not int or schema < 1:
        raise Stop("catalog.json: falta schema o no es un número", 1)
    if schema > SCHEMA:
        raise Stop(f"catalog.json usa el formato {schema} y este script conoce hasta el {SCHEMA}: actualiza la base", 1)
    return catalog


# Forma de cada parte. Una lista de un elemento describe cada entrada de esa lista.
LICENSE = {"id": str, "file": str, "added": bool}
RISK = {"finding": str, "reason": str, "date": "date"}
VERSION = {
    "status": ("current", "previous", "retired"), "commit": COMMIT, "label": str, "path": "optional",
    "license": LICENSE, "requires": [{"name": str}], "services": [str],
    "sends": [{"what": str, "to": str, "enable": str}],
    "downloads": [{"name": str, "from": str, "version": EXACT_VERSION}], "settings": dict,
    "files": int, "size_kb": int, "fingerprint": FINGERPRINT, "review": str, "approved": "date",
    "accepted_risks": [RISK],
}
SKILL = {
    "name": NAME, "purpose": str, "repository": REPOSITORY, "status": ("available", "excluded"),
    "activation": ("auto", "command"), "related": [str], "not_included": [str], "notes": [str],
    "versions": [VERSION],
}
CATALOG = {"schema": int, "updated": "date", "source": {"repository": REPOSITORY, "ref": str}, "skills": list}


def is_date(value):
    try:
        return isinstance(value, str) and bool(datetime.date.fromisoformat(value))
    except ValueError:
        return False


def check_shape(value, shape, where):
    """Compara un valor con su forma y devuelve un mensaje por cada diferencia."""
    if isinstance(shape, dict):
        if not isinstance(value, dict):
            yield f"{where}: debe ser un objeto"
            return
        for key, expected in shape.items():
            if key in value:
                yield from check_shape(value[key], expected, f"{where}.{key}")
            else:
                yield f"{where}.{key}: falta"
    elif isinstance(shape, list):
        if not isinstance(value, list):
            yield f"{where}: debe ser una lista"
            return
        for index, item in enumerate(value):
            yield from check_shape(item, shape[0], f"{where}[{index}]")
    elif isinstance(shape, tuple):
        if value not in shape:
            yield f"{where}: {value!r} no es uno de {', '.join(shape)}"
    elif isinstance(shape, re.Pattern):
        if not isinstance(value, str) or not shape.fullmatch(value):
            yield f"{where}: valor no válido, {value!r}"
    elif shape == "date":
        if not is_date(value):
            yield f"{where}: debe ser una fecha AAAA-MM-DD"
    elif shape == "optional":
        if not isinstance(value, str):
            yield f"{where}: debe ser un texto"
    elif type(value) is not shape or (shape is str and not value.strip()):
        yield f"{where}: falta su valor o no es del tipo esperado"


def check_skill(skill, names):
    """Reglas de una ficha que ya tiene la forma correcta."""
    name, versions = skill["name"], skill["versions"]
    for related in skill["related"]:
        if related not in names:
            yield f"{name}: se apoya en {related}, que no está en el catálogo"
    if skill["status"] == "excluded":
        problems = list(check_shape(skill.get("excluded"), {"reason": str, "date": "date", "review": str},
                                    f"{name}.excluded"))
        yield from problems
        if versions:
            yield f"{name}: está excluida y no puede tener versiones"
        if not problems:
            yield from check_review(skill["excluded"]["review"], name)
        return
    current = [index for index, version in enumerate(versions) if version["status"] == "current"]
    if len(current) > 1:
        yield f"{name}: tiene más de una versión vigente"
    elif current and current != [0]:
        yield f"{name}: la versión vigente debe ser la primera de la lista"
    commits = [version["commit"] for version in versions]
    for commit in sorted({commit for commit in commits if commits.count(commit) > 1}):
        yield f"{name}: el commit {commit[:7]} está repetido"
    for version in versions:
        yield from check_version(skill, version)


def check_version(skill, version):
    name, commit = skill["name"], version["commit"]
    where = f"{name} {commit[:7]}"
    folder = (version["path"] or skill["repository"]).rsplit("/", 1)[-1]
    if folder != name:
        yield f"{where}: el nombre no coincide con su carpeta original, {folder}"
    try:
        check_paths([path for path in (version["path"], version["license"]["file"]) if path])
    except Stop as error:
        yield f"{where}: {error}"
    for download in version["downloads"]:
        if download["from"].casefold() == "npm" and not NPM_VERSION.fullmatch(download["version"]):
            yield f"{where}: {download['name']} {download['version']} es un rango en npm; faltan sus tres números"
    for key, value in version["settings"].items():
        if not isinstance(value, str):
            yield f"{where}: el ajuste {key} debe ser un texto"
    if version["status"] == "retired":
        yield from check_shape(version.get("retired"), {"date": "date", "reason": str}, f"{where}.retired")
    if version["review"] != f"reviews/{name}-{commit[:7]}.md":
        yield f"{where}: review debe ser reviews/{name}-{commit[:7]}.md"
        return
    yield from check_review(version["review"], name, version)


def check_review(file, name, version=None):
    """El análisis respalda exactamente esa versión, y sus hallazgos graves están aceptados."""
    if not re.fullmatch(rf"reviews/{re.escape(name)}-[0-9a-f]{{7}}\.md", file):
        yield f"{name}: {file} no es una ruta de análisis válida"
        return
    try:
        text = in_state(file).read_text(encoding="utf-8")
    except FileNotFoundError:
        yield f"{file}: no existe"
        return
    declared = re.findall(r"^- \*\*(Skill|Commit|Huella)\*\*: *(\S+) *$", text, re.M)
    expected = [("Skill", name)]
    if version:
        expected += [("Commit", version["commit"]), ("Huella", version["fingerprint"])]
    for label, value in expected:
        if [found for key, found in declared if key == label] != [value]:
            yield f"{file}: {label} no coincide con la ficha"

    findings = dict(read_findings(text))
    for finding, severity in findings.items():
        if severity not in ("grave", "media", "baja"):
            yield f"{file}: {finding} tiene una gravedad desconocida, {severity.capitalize()}"
    if version and version["status"] != "retired":
        severe = {finding for finding, severity in findings.items() if severity == "grave"}
        accepted = {risk["finding"] for risk in version["accepted_risks"]}
        for finding in sorted(severe - accepted):
            yield f"{file}: {finding} es grave y la ficha no lo acepta en accepted_risks"
        for finding in sorted(accepted - severe):
            yield f"{name}: acepta {finding}, que no es un hallazgo grave de su análisis"


def read_findings(text):
    """(identificador, gravedad) de cada fila de la tabla de hallazgos."""
    section = re.search(r"^## Hallazgos$(.*?)(?=^## |\Z)", text, re.M | re.S)
    for line in section.group(1).splitlines() if section else ():
        cells = [cell.strip(" *`") for cell in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) > 1 and cells[0] != "Id" and cells[0].strip("-:"):
            yield cells[0], cells[1].casefold()


def settings_gaps(skill, version, settings):
    """(sección, clave, valor) de lo que falta en settings.json para esa versión."""
    env, overrides = settings.get("env"), settings.get("skillOverrides")
    for key, value in version["settings"].items():
        if not isinstance(env, dict) or env.get(key) != value:
            yield "env", key, value
    if skill["activation"] == "command":
        if not isinstance(overrides, dict) or overrides.get(skill["name"]) != COMMAND_ONLY:
            yield "skillOverrides", skill["name"], COMMAND_ONLY


def check_catalog(catalog, settings):
    yield from check_shape(catalog, CATALOG, "catalog.json")
    skills = catalog.get("skills")
    if not isinstance(skills, list):
        return
    names = [skill.get("name") for skill in skills if isinstance(skill, dict)]
    names = [name for name in names if isinstance(name, str)]
    for name in sorted({name for name in names if names.count(name) > 1}):
        yield f"{name}: nombre repetido"
    for index, skill in enumerate(skills):
        label = skill.get("name") if isinstance(skill, dict) else None
        problems = list(check_shape(skill, SKILL, label if isinstance(label, str) and label else f"skills[{index}]"))
        yield from problems
        if problems:
            continue
        yield from check_skill(skill, names)
        for version in skill["versions"]:
            if version["status"] == "current":
                for section, key, value in settings_gaps(skill, version, settings):
                    yield f"settings.json: {section}.{key} debe ser {value!r}, por {skill['name']}"


# --- Comandos -----------------------------------------------------------------

def checked(pattern, message):
    def convert(value):
        if not pattern.fullmatch(value):
            raise argparse.ArgumentTypeError(message)
        return value
    return convert


def check_output(folder):
    """Claude Code podría cargar lo que quede en el proyecto o en su configuración sin revisar."""
    folder = Path(folder).expanduser().resolve()
    # samefile y no el texto: macOS abre la misma carpeta escrita con otras mayúsculas.
    inside = any(parent.exists() and parent.samefile(ROOT) for parent in (folder, *folder.parents))
    if inside or any(part.casefold().startswith(".claude") for part in folder.parts):
        raise Stop("--output debe quedar fuera del proyecto y de toda carpeta de Claude Code.")
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise Stop("--output debe ser una carpeta vacía.")
    return folder


def measure(options):
    if options.path:
        check_paths([options.path])
    if options.license and ("/" in options.license or not options.path):
        raise Stop("--license es un archivo de la raíz, y solo aplica si la skill vive en una carpeta.")
    output = check_output(options.output) if options.output else None

    files = fetch_skill(options.repository, options.commit, options.path, options.license)
    with workspace() as folder:
        origin = find_origin(options.repository, options.commit, folder)
    if SKILL_FILE not in files:
        raise Stop(f"Esa carpeta no es una skill: falta {SKILL_FILE}.")
    entries = digests(files)

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
            ready = Path(temporary) / "files"
            ready.mkdir()
            write_files(files, ready)
            if scan(ready) != entries:
                raise Stop("Lo escrito en el disco no coincide con lo descargado.")
            ready.replace(output)

    header = files[SKILL_FILE][1].decode("utf-8", "replace").split("---", 2)
    found = re.search(r"^name:[ \t]*[\"']?([^\s\"']+)", header[1], re.M) if len(header) == 3 else None
    name = found.group(1) if found else "Sin información registrada"
    folder = (options.path or options.repository).rsplit("/", 1)[-1]
    licenses = [path for path in files if re.match(r"(licen[cs]e|copying)", path, re.I) and "/" not in path]

    print(f"Nombre: {name}")
    print(f"Repositorio: {options.repository}")
    print(f"Commit: {options.commit}")
    print(f"Origen: {origin}")
    print(f"Carpeta: {options.path or 'raíz del repositorio'}")
    print(f"Licencia: {', '.join(sorted(licenses)) or 'no está en la carpeta; indícala con --license'}")
    print(f"Archivos: {len(files)}")
    print(f"Peso: {-(-sum(len(content) for _, content in files.values()) // 1024)} KB")
    print(f"Huella: {fingerprint(entries)}")
    if name != folder:
        print(f"Aviso: SKILL.md se llama {name} y su carpeta, {folder}. La ficha exige que coincidan.")
    loaded = sorted(path for path in files if LOADED_FILES.search(path))
    if loaded:
        print(f"Aviso: Claude Code puede cargar estos archivos como instrucciones: {', '.join(loaded)}")
    return 0


def validate(options):
    catalog = load_catalog()
    problems = list(check_catalog(catalog, load_json(in_claude("settings.json"))))
    for problem in problems:
        print(problem)
    print(f"No conforme: {len(problems)} incumplimientos" if problems
          else f"Conforme: {len(catalog['skills'])} skills")
    return 1 if problems else 0


def build_parser():
    # Sin abreviaturas: una opción escrita a medias eludiría las reglas de settings.json.
    parser = argparse.ArgumentParser(description="Catálogo de skills de terceros.", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", metavar="comando", required=True)

    command = commands.add_parser("measure", allow_abbrev=False,
                                  help="calcula archivos, peso y huella para armar una ficha")
    command.add_argument("repository", metavar="repositorio",
                         type=checked(REPOSITORY, "debe ser https://github.com/<dueño>/<repo>"))
    command.add_argument("commit", type=checked(COMMIT, "debe ser un commit de 40 caracteres"))
    command.add_argument("--path", default="", metavar="CARPETA", help="carpeta de la skill en el repositorio")
    command.add_argument("--license", metavar="ARCHIVO", help="licencia de la raíz, si la carpeta no la trae")
    command.add_argument("--output", metavar="CARPETA", help="deja el contenido en una carpeta vacía")
    command.set_defaults(run=measure)

    command = commands.add_parser("validate", allow_abbrev=False,
                                  help="comprueba el catálogo, sus análisis y la configuración")
    command.set_defaults(run=validate)
    return parser


def main(arguments=None):
    options = build_parser().parse_args(arguments)
    try:
        return options.run(options)
    except Stop as stop:
        print(stop)
        return stop.code
    except KeyboardInterrupt:
        print("Interrumpido. No quedó ningún cambio.")
    except OSError as error:
        print(f"No se pudo completar: {error}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
