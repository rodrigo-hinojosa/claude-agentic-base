#!/usr/bin/env python3
"""Catálogo de skills de terceros de la base.

Uso, desde cualquier carpeta del proyecto:

    python3 .claude/scripts/third-party-skills.py <comando> [opciones]

    list              muestra el catálogo y lo que está instalado
    show <skill>      muestra la ficha completa de una skill
    install           instala la selección del proyecto: es el comando después de clonar
    install <skill>…  suma skills a la selección y las instala; con --all, todas

    --yes                 aplica sin preguntar
    --include-duplicates  instala también las que ya tienes por otra vía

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
    3  falta confirmar; se mostró el plan y no cambió nada
"""
import argparse
import contextlib
import datetime
import hashlib
import json
import os
import re
import shutil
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
IGNORE_START = "# inicio: skills de terceros (lo mantiene third-party-skills.py)"
IGNORE_END = "# fin: skills de terceros"

NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
REPOSITORY = re.compile(r"https://github\.com/[A-Za-z0-9-]+/(?!\.{1,2}$)[A-Za-z0-9._-]+(?<!\.git)")
COMMIT = re.compile(r"[0-9a-f]{40}")
FINGERPRINT = re.compile(r"[0-9a-f]{64}")
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*")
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


def reject_links(*paths):
    """Un enlace podría llevar una escritura, o la limpieza de .work, a archivos de la persona."""
    for path in paths:
        if path.resolve() != path:
            raise Stop(f"{path.relative_to(ROOT)} es un enlace o pasa por uno. No se escribe ahí.")


@contextlib.contextmanager
def workspace():
    """Carpeta temporal dentro del proyecto. Se borra siempre al salir."""
    base = in_state(".work")
    reject_links(base)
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


def read_catalog():
    catalog = load_json(in_state("catalog.json"))
    schema = catalog.get("schema")
    if type(schema) is not int or schema < 1:
        raise Stop("catalog.json: falta schema o no es un número", 1)
    if schema > SCHEMA:
        raise Stop(f"catalog.json usa el formato {schema} y este script conoce hasta el {SCHEMA}: actualiza la base", 1)
    return catalog


def load_catalog():
    """El catálogo ya comprobado: lo que sigue puede confiar en su forma."""
    catalog = read_catalog()
    problems = list(check_catalog(catalog))
    if problems:
        raise Stop(f"El catálogo tiene {len(problems)} incumplimientos. Revísalos con validate.", 1)
    return catalog


def load_settings():
    return load_json(in_claude("settings.json")) if in_claude("settings.json").exists() else {}


def load_selection(catalog):
    """{skill: commit} que eligió el proyecto. Solo admite lo que está en el catálogo."""
    path = in_state("selection.json")
    if read_text(path) is None:
        return {}
    content = load_json(path)
    selected = content.get("skills")
    if content.get("schema") != SCHEMA or not isinstance(selected, dict):
        raise Stop("selection.json: formato desconocido", 1)
    skills = by_name(catalog)
    for name, commit in selected.items():
        if name not in skills:
            raise Stop(f"selection.json: {name!r} no está en el catálogo", 1)
        if skills[name]["status"] != "excluded" and not find_version(skills[name], commit):
            raise Stop(f"selection.json: {name} pide el commit {commit!r}, que no está en el catálogo. "
                       "Trae el catálogo vigente, o quita la skill y vuelve a instalarla.", 1)
    return selected


def by_name(catalog):
    return {skill["name"]: skill for skill in catalog["skills"]}


def find_version(skill, commit):
    return next((version for version in skill["versions"] if version["commit"] == commit), None)


def current_version(skill):
    return next((version for version in skill["versions"] if version["status"] == "current"), None)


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
CATALOG = {"schema": int, "updated": "date", "source": {"repository": REPOSITORY, "ref": REF}, "skills": list}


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
    elif shape is str and not value.isprintable():
        yield f"{where}: tiene caracteres de control, que podrían alterar lo que se ve en la terminal"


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


def check_catalog(catalog):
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


# --- Proyecto -----------------------------------------------------------------

ABSENT, FOREIGN, MODIFIED, INTACT = "faltante", "ajena", "modificada", "intacta"


def folder_of(name):
    return in_claude("skills", name)


def record_of(name):
    """Manifiesto local. Que exista indica que la carpeta la instaló este script."""
    return in_state("installed", f"{name}.manifest")


def local_state(skill, commit):
    """(estado, versión) de lo que hay en el disco. Decide el contenido, no el manifiesto local.

    Si dos versiones tienen el mismo contenido, se toma la del commit pedido.
    """
    folder = folder_of(skill["name"])
    if not os.path.lexists(folder):
        return ABSENT, None
    if not record_of(skill["name"]).is_file():
        return FOREIGN, None
    if folder.is_symlink() or not folder.is_dir():
        return MODIFIED, None
    found = fingerprint(scan(folder))
    same = [version for version in skill["versions"] if version["fingerprint"] == found]
    if not same:
        return MODIFIED, None
    return INTACT, next((version for version in same if version["commit"] == commit), same[0])


# --- Escritura ----------------------------------------------------------------

@contextlib.contextmanager
def exclusive():
    """Una escritura a la vez. Al entrar repone lo que dejó una ejecución cortada de golpe."""
    import fcntl  # solo aquí, para que los comandos de lectura no dependan de él

    work = in_state(".work")
    previous = work / "previous"
    reject_links(in_claude("skills"), in_state("installed"), work, previous, work / "lock")
    work.mkdir(parents=True, exist_ok=True)
    with open(work / "lock", "a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop("Hay otra ejecución en curso. Espera a que termine y repite el comando.")
        for kept in list(previous.iterdir()) if previous.is_dir() else ():
            if not os.path.lexists(folder_of(kept.name)):
                os.replace(kept, folder_of(kept.name))
        for rest in list(work.iterdir()):
            if rest.is_dir() and not rest.is_symlink():
                shutil.rmtree(rest)
            elif rest.name != "lock":
                rest.unlink()
        yield


def read_text(path):
    """Texto tal cual, sin convertir saltos de línea. None si el archivo no existe."""
    if path.is_symlink():
        raise Stop(f"{path.relative_to(ROOT)} es un enlace. Reemplázalo por un archivo.", 1)
    try:
        return path.read_bytes().decode("utf-8")
    except FileNotFoundError:
        return None
    except UnicodeDecodeError:
        raise Stop(f"{path.relative_to(ROOT)} no está en UTF-8.", 1)


def write_text(path, text):
    """Reemplaza un archivo de una vez. Sin texto, lo borra."""
    if text is None:
        with contextlib.suppress(FileNotFoundError):
            path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = in_state(".work", "text")
    temporary.write_bytes(text.encode())
    temporary.chmod(0o644)
    os.replace(temporary, path)


def ignore_text(text, names):
    """Contenido de .claude/skills/.gitignore. Solo cambia lo que está entre las marcas."""
    lines = (text or "").splitlines(keepends=True)
    marks = [index for index, line in enumerate(lines) if line.strip() in (IGNORE_START, IGNORE_END)]
    if marks and [lines[index].strip() for index in marks] != [IGNORE_START, IGNORE_END]:
        raise Stop(".claude/skills/.gitignore tiene incompletas las marcas de este script. "
                   "Borra las que queden y repite el comando.", 1)
    first, last = marks or (len(lines), len(lines) - 1)
    before, after = "".join(lines[:first]), "".join(lines[last + 1:])
    if names and before and not before.endswith("\n"):
        before += "\n"
    block = [IGNORE_START, *(f"/{name}/" for name in sorted(names)), IGNORE_END] if names else []
    return before + "".join(f"{line}\n" for line in block) + after or None


def apply_changes(changes, selection):
    """Cambia skills instaladas, su manifiesto, la exclusión de git y la selección.

    `changes` es {skill: archivos}, o None para quitarla. Si algo falla, todo vuelve a como estaba.
    """
    ignore, chosen = in_claude("skills", ".gitignore"), in_state("selection.json")
    undo = []

    def change_text(path, text):
        before = read_text(path)
        if text != before:
            undo.append(lambda: write_text(path, before))
            write_text(path, text)

    def move(source, target):
        def back():
            if os.path.lexists(target) and not os.path.lexists(source):
                os.replace(target, source)
        undo.append(back)
        os.replace(source, target)

    def ignored():
        """Lo elegido y lo instalado: así nada queda visible para git en ningún momento."""
        return {*selection, *(path.stem for path in in_state("installed").glob("*.manifest"))}

    with workspace() as folder:
        for name, files in changes.items():
            if files is not None:
                (folder / name).mkdir()
                write_files(files, folder / name)
                if scan(folder / name) != digests(files):
                    raise Stop("Lo escrito en el disco no coincide con lo descargado.")
        previous = in_state(".work", "previous")
        previous.mkdir(exist_ok=True)
        in_claude("skills").mkdir(exist_ok=True)
        try:
            change_text(ignore, ignore_text(read_text(ignore), ignored() | set(changes)))
            for name, files in changes.items():
                if files is not None:
                    change_text(record_of(name), manifest(digests(files)))
                if os.path.lexists(folder_of(name)):
                    move(folder_of(name), previous / name)
                if files is not None:
                    move(folder / name, folder_of(name))
                else:
                    change_text(record_of(name), None)
            content = {"schema": SCHEMA, "skills": dict(sorted(selection.items()))}
            change_text(chosen, json.dumps(content, indent=2) + "\n" if selection else None)
            change_text(ignore, ignore_text(read_text(ignore), ignored()))
        except BaseException:
            # Si reponer también falla, la copia anterior queda en previous para la próxima ejecución.
            for action in reversed(undo):
                action()
            raise
        for name in changes:
            shutil.rmtree(previous / name, ignore_errors=True)
        with contextlib.suppress(OSError):
            previous.rmdir()


# --- Duplicados ---------------------------------------------------------------

def config_folder():
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def active_plugins():
    """[(nombre, carpeta)] de los plugins que cargan en este proyecto. None si no se pudo saber."""
    program = shutil.which("claude")
    if not program:
        return None
    try:
        result = subprocess.run([program, "plugin", "list", "--json"], cwd=ROOT, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30, check=True)
        found = []
        for plugin in json.loads(result.stdout):
            other = plugin["scope"] in ("project", "local") and Path(plugin.get("projectPath") or "/").resolve() != ROOT
            folder = plugin.get("installPath")  # los integrados en Claude Code no la traen
            if plugin["enabled"] and folder and not other:
                found.append((plugin["id"].split("@")[0], Path(folder)))
        return found
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, AttributeError):
        return None


def plugin_provides(plugin, folder, name):
    """Si un plugin carga esa skill: en skills/, en su raíz o en las carpetas que declara."""
    def declared(file, pick):
        try:
            paths = pick(json.loads((folder / ".claude-plugin" / file).read_text(encoding="utf-8")))
            return [paths] if isinstance(paths, str) else [path for path in paths or () if isinstance(path, str)]
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return []

    # Si el plugin es parte de un repositorio, su entrada nombra las únicas skills que carga.
    paths = declared("marketplace.json", lambda content: next(
        (entry.get("skills") for entry in content["plugins"] if entry["name"] == plugin), None))
    if not paths:
        paths = ["skills", ".", *declared("plugin.json", lambda content: content.get("skills"))]
        if plugin == name and (folder / SKILL_FILE).is_file():
            return True
    return any((folder / path / name / SKILL_FILE).is_file()
               or (Path(path).name == name and (folder / path / SKILL_FILE).is_file()) for path in paths)


def duplicates(skill, plugins):
    """Dónde más tiene la persona esa skill, y qué pasa si se instala igual."""
    name, personal = skill["name"], config_folder() / "skills"
    if (personal / name / SKILL_FILE).is_file():
        yield "ya la tienes como skill personal. Claude Code usa esa, así que la del proyecto no tendría efecto."
    if any(personal.glob(f"synced/*/{name}/{SKILL_FILE}")):
        yield f"ya la tienes en claude.ai. Si la instalas, /{name} usará la del proyecto."
    for plugin, folder in plugins or ():
        if plugin_provides(plugin, folder, name):
            yield (f"ya la tienes en el plugin {plugin}. Si la instalas, cargan las dos: /{name} y /{plugin}:{name}."
                   + (" La del plugin puede activarse sola: usarla solo con su comando no rige para plugins."
                      if skill["activation"] == "command" else ""))


# --- Presentación -------------------------------------------------------------

def show_date(value):
    return "-".join(reversed(value.split("-")))


def weight(version):
    return f"{version['size_kb']:,} KB".replace(",", ".")


def usage(skill):
    return f"solo con /{skill['name']}" if skill["activation"] == "command" else f"con /{skill['name']} o sola"


def requirement(entry):
    if "command" not in entry:
        return f"{entry['name']}: no comprobado"
    found = isinstance(entry["command"], str) and shutil.which(entry["command"])
    return f"{entry['name']}: " + ("encontrado, sin revisar su versión" if found else "no se encontró en esta máquina")


def card(skill, version):
    """Lo que la persona debe saber antes de instalar."""
    license = version["license"]
    yield f"Peso: {weight(version)} en {version['files']} archivos"
    yield f"Licencia: {license['id']}, en {license['file']}" + (
        ", que se agrega desde la raíz del repositorio" if license["added"] else "")
    yield f"Se usa: {usage(skill)}"
    for title, entries in (
        ("Requisitos", [requirement(entry) for entry in version["requires"]]),
        ("Servicios externos", version["services"]),
        ("Puede enviar datos. Queda apagado salvo en el caso que se indica",
         [f"{entry['what']}. Destino: {entry['to']}. Caso: {entry['enable']}" for entry in version["sends"]]),
        ("Descarga al usarse, sin que se haya analizado por dentro",
         [f"{entry['name']} {entry['version']}, desde {entry['from']}" for entry in version["downloads"]]),
        ("Avisos", skill["notes"]),
        ("Riesgos graves que la base aceptó",
         [f"{risk['finding']}: {risk['reason']}" for risk in version["accepted_risks"]]),
        ("Se apoya en", skill["related"]),
        ("Cita y no está en el catálogo", skill["not_included"]),
    ):
        if entries:
            yield f"{title}:"
            yield from (f"  - {entry}" for entry in entries)
    yield f"Análisis: .claude/third-party-skills/{version['review']}"


def list_skills(options):
    catalog = load_catalog()
    selection = load_selection(catalog)
    print(f"Catálogo del {show_date(catalog['updated'])}\n")
    for skill in catalog["skills"]:
        name, version = skill["name"], current_version(skill)
        if folder_of(name).is_dir() and record_of(name).is_file():
            state = "instalada"
        elif name in selection:
            state = "elegida, falta instalarla"
        else:
            state = "disponible"
        if skill["status"] == "excluded":
            detail = f"excluida: {skill['excluded']['reason']}"
        elif version:
            detail = f"{version['label']:<12}{weight(version):>10}   {state}, se usa {usage(skill)}"
        elif skill["versions"] and skill["versions"][0]["status"] == "retired":
            detail = f"retirada: {skill['versions'][0]['retired']['reason']}"
        else:
            detail = "sin versión vigente"
        print(f"{name:<32}{detail}\n    {skill['purpose']}")
    return 0


def show(options):
    skill = by_name(load_catalog()).get(options.skill)
    if not skill:
        raise Stop(f"{options.skill} no está en el catálogo. Los nombres se ven con list.", 1)
    print(f"{skill['name']}: {skill['purpose']}")
    print(f"Repositorio: {skill['repository']}")
    if skill["status"] == "excluded":
        excluded = skill["excluded"]
        print(f"Estado: excluida el {show_date(excluded['date'])}. {excluded['reason']}")
        print(f"Análisis: .claude/third-party-skills/{excluded['review']}")
        return 0
    states = {"current": "vigente", "previous": "anterior", "retired": "retirada"}
    for index, version in enumerate(skill["versions"]):
        state = states[version["status"]]
        if version["status"] == "retired":
            state += f" el {show_date(version['retired']['date'])}. {version['retired']['reason']}"
        if index:
            print(f"Otra versión: {version['label']}, {version['commit']}, {state}")
            continue
        print(f"Versión: {version['label']}, {state}")
        print(f"Commit: {version['commit']}")
        print(f"Carpeta: {version['path'] or 'raíz del repositorio'}")
        print(f"Huella: {version['fingerprint']}")
        print(f"Aprobada: {show_date(version['approved'])}")
        print("\n".join(card(skill, version)))
    return 0


# --- Instalación --------------------------------------------------------------

def worst(codes):
    """Con varias skills, el comando termina con el código más grave."""
    return min(codes, key=(2, 1, 3, 0).index, default=0)


def confirmed(options):
    if options.yes:
        return True
    if sys.stdin and sys.stdin.isatty():
        with contextlib.suppress(EOFError):
            return input("\n¿Aplicar? [s/N] ").strip().casefold() in ("s", "si", "sí")
        return False
    print("\nFalta confirmar: nada cambió. Para aplicar el plan, repite el comando con --yes.")
    return False


def check_settings(skill, version, settings):
    """El script no cambia la configuración: muestra lo que falta y se detiene."""
    gaps = {}
    for section, key, value in settings_gaps(skill, version, settings):
        gaps.setdefault(section, {})[key] = value
    if gaps:
        raise Stop("a .claude/settings.json le falta esto. Agrégalo y repite el comando:\n"
                   + json.dumps(gaps, indent=2, ensure_ascii=False), 1)


def download(skill, version):
    license = version["license"]
    files = fetch_skill(skill["repository"], version["commit"], version["path"],
                        license["file"] if license["added"] else None)
    if fingerprint(digests(files)) != version["fingerprint"]:
        raise Stop("la huella de lo descargado no coincide con el catálogo. No se instaló.")
    return files


def newer_notice(skill, version):
    current = current_version(skill)
    if current and current["commit"] != version["commit"]:
        return f" Hay una más nueva, {current['label']}: se cambia con update {skill['name']}."
    return ""


def version_to_install(skill, commit):
    """La que fija la selección o, si es nueva en el proyecto, la vigente."""
    if skill["status"] == "excluded":
        raise Stop(f"está excluida. {skill['excluded']['reason']}", 1)
    version = find_version(skill, commit) if commit else current_version(skill) or skill["versions"][0]
    if version["status"] == "retired":
        raise Stop(f"{version['label']} se retiró el {show_date(version['retired']['date'])}. "
                   f"{version['retired']['reason']}", 1)
    return version


def install(options):
    with exclusive():
        catalog = load_catalog()
        selection, settings, skills = load_selection(catalog), load_settings(), by_name(catalog)
        names = options.skills or list(selection)
        if options.all:
            names = [skill["name"] for skill in catalog["skills"] if current_version(skill)]
        if not names:
            print("Este proyecto no tiene skills elegidas. Míralas con list e instala con install <skill>.")
            return 0

        codes, plan = [], []
        for name in dict.fromkeys(names):
            try:
                if name not in skills:
                    raise Stop("no está en el catálogo. Los nombres se ven con list.", 1)
                skill = skills[name]
                version = version_to_install(skill, selection.get(name))
                state, found = local_state(skill, version["commit"])
                if state == FOREIGN:
                    raise Stop(f"ya existe .claude/skills/{name} y no la instaló este script. No se toca.", 1)
                if state == MODIFIED:
                    raise Stop("tiene cambios locales. No se toca. Míralos con verify.", 1)
                check_settings(skill, version, settings)
                ready = state == INTACT and found["fingerprint"] == version["fingerprint"]
                if ready and name in selection:
                    print(f"{name}: ya está instalada, {version['label']}.{newer_notice(skill, version)}")
                    continue
                plan.append((skill, version, found, ready))
            except Stop as stop:
                print(f"{name}: {stop}")
                codes.append(stop.code)

        omitted = set()
        if any(found is None for _, _, found, _ in plan):
            plugins = active_plugins()
            print(f"Duplicados: se revisó {config_folder()}"
                  + ("" if plugins is not None else ". Plugins: no comprobado, no se pudieron consultar"))
            for skill, _, found, _ in plan:
                for reason in duplicates(skill, plugins) if found is None else ():
                    print(f"{skill['name']}: {reason}")
                    if not options.include_duplicates:
                        omitted.add(skill["name"])
        if omitted:
            print(f"Se omite en esta máquina: {', '.join(sorted(omitted))}. "
                  "Para instalar igual, agrega --include-duplicates.")

        chosen = {*selection, *(skill["name"] for skill, *_ in plan)}
        plan = [item for item in plan if item[0]["name"] not in omitted or item[0]["name"] not in selection]
        if not plan:
            return worst(codes)
        for skill, version, found, ready in plan:
            name = skill["name"]
            if name in omitted or ready:
                print(f"\n{name} {version['label']}: solo se agrega a la selección del proyecto.")
                continue
            print(f"\n{name} {version['label']}: {skill['purpose']}.{newer_notice(skill, version)}")
            if found:
                print(f"  Reemplaza a {found['label']}, que está intacta.")
            print("\n".join(f"  {line}" for line in card(skill, version)))
            missing = [related for related in skill["related"] if related not in chosen]
            if missing:
                print(f"  Falta en tu selección: {', '.join(missing)}. Para sumarla: install {' '.join(missing)}")
        if not confirmed(options):
            return worst([*codes, 3])

        print()
        before = selection
        for skill, version, _, ready in plan:
            name = skill["name"]
            try:
                only_selection = name in omitted or ready
                changes = {} if only_selection else {name: download(skill, version)}
                updated = {**selection, name: version["commit"]}
                apply_changes(changes, updated)
                selection = updated
                print(f"{name}: {'agregada a la selección' if only_selection else 'instalada'}, {version['label']}.")
            except (Stop, OSError) as error:
                print(f"{name}: {error}")
                codes.append(error.code if isinstance(error, Stop) else 2)
        if selection != before:
            print("Versiona .claude/third-party-skills/selection.json y .claude/skills/.gitignore.")
        return worst(codes)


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
    catalog = read_catalog()
    problems = list(check_catalog(catalog))
    if not problems:
        settings = load_settings()
        problems = [f"settings.json: {section}.{key} debe ser {value!r}, por {skill['name']}"
                    for skill in catalog["skills"] if current_version(skill)
                    for section, key, value in settings_gaps(skill, current_version(skill), settings)]
    for problem in problems:
        print(problem)
    print(f"No conforme: {len(problems)} incumplimientos" if problems
          else f"Conforme: {len(catalog['skills'])} skills")
    return 1 if problems else 0


def build_parser():
    # Sin abreviaturas: una opción escrita a medias eludiría las reglas de settings.json.
    parser = argparse.ArgumentParser(description="Catálogo de skills de terceros.", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", metavar="comando", required=True)

    command = commands.add_parser("list", allow_abbrev=False, help="muestra el catálogo y lo que está instalado")
    command.set_defaults(run=list_skills)

    command = commands.add_parser("show", allow_abbrev=False, help="muestra la ficha completa de una skill")
    command.add_argument("skill")
    command.set_defaults(run=show)

    command = commands.add_parser("install", allow_abbrev=False,
                                  help="instala la selección del proyecto, o las skills que se indiquen")
    command.add_argument("skills", nargs="*", metavar="skill")
    command.add_argument("--all", action="store_true", help="todas las disponibles")
    command.add_argument("--include-duplicates", action="store_true",
                         help="instala también las que ya tienes por otra vía")
    command.add_argument("--yes", action="store_true", help="aplica sin preguntar")
    command.set_defaults(run=install)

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
    parser = build_parser()
    options = parser.parse_args(arguments)
    if getattr(options, "all", False) and options.skills:
        parser.error("--all no se combina con nombres de skills")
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
