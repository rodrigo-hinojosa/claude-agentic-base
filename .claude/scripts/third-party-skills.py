#!/usr/bin/env python3
"""Catálogo de skills de terceros de la base.

Uso, desde cualquier carpeta del proyecto:

    python3 .claude/scripts/third-party-skills.py <comando> [opciones]

    list              muestra el catálogo y lo que está instalado
    show <skill>      muestra la ficha completa de una skill
    install           instala la selección del proyecto: es el comando después de clonar
    install <skill>…  suma skills a la selección y las instala; con --all, todas
    verify            compara lo instalado con el catálogo, sin red y sin cambiar nada
    update [skill]…   lleva las elegidas a la versión vigente del catálogo
    remove <skill>…   borra las instaladas y las saca de la selección
    refresh           trae el catálogo vigente de la base

    --yes                  aplica sin preguntar
    --include-duplicates   instala también las que ya tienes por otra vía
    --discard-changes      deja que update y remove borren cambios locales
    --from <base>          install, update y refresh usan esa copia de la base: una carpeta o su dirección

Para quien mantiene la base:

    measure <repositorio> <commit> [--path <carpeta>] [--license <archivo>] [--output <carpeta>]
              calcula archivos, peso y huella para armar una ficha
    validate  comprueba el catálogo, sus análisis y la configuración

El contenido se descarga solo del repositorio original y del commit exacto. Se lee
de los objetos de Git, sin checkout, y el script nunca ejecuta código de una skill.

Códigos de salida:
    0  hecho, o todo conforme
    1  hay algo que corregir; se lista uno por línea
    2  no se pudo completar, y no quedó ningún cambio, salvo en lo que el mensaje nombre
    3  falta confirmar; se mostró el plan y no cambió nada
"""
import argparse
import collections
import contextlib
import datetime
import fnmatch
import functools
import hashlib
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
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
# Topes para lo que viene de afuera: un archivo de texto, los archivos de una skill y el largo de sus
# rutas, y lo que Git devuelve, escribe en un archivo y tarda.
READ_LIMIT = 1024 * 1024
FILE_LIMIT, PATH_LIMIT, DEPTH_LIMIT = 5000, 300, 32
OUTPUT_LIMIT = 64 * 1024 * 1024
TIME_LIMIT = 600

NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
REPOSITORY = re.compile(r"https://github\.com/[A-Za-z0-9-]+/(?!\.{1,2}$)[A-Za-z0-9._-]+(?<!\.git)")
COMMIT = re.compile(r"[0-9a-f]{40}")
FINGERPRINT = re.compile(r"[0-9a-f]{64}")
# Con `..` o `/.`, que Git tampoco acepta, un enlace a la base llevaría a otro repositorio.
REF = re.compile(r"(?!.*(\.\.|/\.))[A-Za-z0-9][A-Za-z0-9._/-]*")
# Un comodín, un rango o `latest` dejarían que el programa cambie sin revisión.
EXACT_VERSION = re.compile(r"[0-9]+(\.[0-9]+)+((-|\+|a|b|rc|\.dev|\.post)[0-9A-Za-z]+([.+-][0-9A-Za-z]+)*)?")
# En npm y otros registros `1.2` es un rango: hacen falta tres números. En estos orígenes es una versión.
NPM_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+([-+].*)?")
FULL_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]")
SHORT_VERSIONS = re.compile(r"pypi|python|github", re.I)
# Claude Code los carga como instrucciones o configuración al trabajar en esa carpeta.
LOADED_FILES = re.compile(r"(^|/)(claude(\.local)?\.md$|\.mcp\.json$|\.claude/)", re.I)


class Stop(Exception):
    """Detiene el comando con un mensaje para la persona y un código de salida."""

    def __init__(self, message, code=2):
        super().__init__(message)
        self.code = code


def shown(text):
    """Texto ajeno, listo para mostrar: no puede alterar la terminal ni simular otra línea."""
    return text if text.isprintable() else repr(text)


def repeated(values):
    return sorted(value for value, count in collections.Counter(values).items() if count > 1)


def in_claude(*parts):
    return ROOT.joinpath(".claude", *parts)


def in_state(*parts):
    return in_claude("third-party-skills", *parts)


def is_base():
    """La base se reconoce por sus pruebas: ninguna forma de copiarla las lleva a un proyecto."""
    tests = in_state("tests")
    # listdir y no glob: si no se puede leer, lo informa. Tomar la base por proyecto llevaría a borrar sus análisis.
    return tests.is_dir() and any(fnmatch.fnmatchcase(name, "test_*.py") for name in os.listdir(tests))


# --- Descarga -----------------------------------------------------------------

def clone_url(repository):
    return repository


def git(folder, *args, data=None):
    """Ejecuta Git sin la configuración de la persona ni del sistema, sin credenciales y con topes."""
    import resource  # aquí y no arriba, para que los comandos de lectura no dependan de él

    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_") or key in ("GIT_SSL_CAINFO", "GIT_SSL_CAPATH")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL=PROTOCOL,
               GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="", GIT_NO_LAZY_FETCH="1", GIT_LITERAL_PATHSPECS="1",
               HOME=os.devnull, LC_ALL="C")

    most = resource.getrlimit(resource.RLIMIT_FSIZE)[1]
    size = OUTPUT_LIMIT if most == resource.RLIM_INFINITY else min(most, OUTPUT_LIMIT)

    def limit():
        resource.setrlimit(resource.RLIMIT_FSIZE, (size, most))

    with tempfile.TemporaryFile() as given, tempfile.TemporaryFile() as errors:
        given.write(data or b"")
        given.seek(0)
        try:
            process = subprocess.Popen(["git", *args], cwd=folder, env=env, stdin=given, stdout=subprocess.PIPE,
                                       stderr=errors, start_new_session=True, preexec_fn=limit)
        except FileNotFoundError:
            raise Stop("No se encontró Git. Instálalo y vuelve a intentar.")

        def kill():  # con los programas que Git haya abierto
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(process.pid, signal.SIGKILL)

        timer = threading.Timer(TIME_LIMIT, kill)
        timer.daemon = True
        with process:
            try:
                timer.start()
                output = process.stdout.read(OUTPUT_LIMIT + 1)
                if len(output) > OUTPUT_LIMIT:
                    kill()
                process.wait()
            except BaseException:
                kill()
                raise
            finally:
                timer.cancel()
                if timer.is_alive():
                    timer.join()  # el próximo Git parte con un solo hilo
        errors.seek(0)
        lines = errors.read(READ_LIMIT).decode("utf-8", "replace").split("\n")
        detail = " / ".join(line.strip() for line in lines if line.strip())
        if len(output) > OUTPUT_LIMIT:
            raise Stop(f"Git se cortó: devolvió más de {OUTPUT_LIMIT // 1024} KB.")
        if process.returncode == -signal.SIGKILL:
            raise Stop(f"Git se cortó: tardó más de {TIME_LIMIT // 60} minutos o el sistema lo cerró.")
        # También si el tope alcanzó a un programa que abrió Git.
        if process.returncode == -signal.SIGXFSZ or f"died of signal {signal.SIGXFSZ:d}" in detail:
            raise Stop(f"Git se cortó: un archivo pasó de {size // 1024} KB.")
        if process.returncode:
            raise Stop("Git respondió: " + "".join(c for c in detail if c.isprintable()))
    return output


def reject_links(*paths):
    """Un enlace podría llevar una escritura, o la limpieza de .work, a archivos de la persona."""
    for path in paths:
        if path.resolve() != path:
            raise Stop(f"{path.relative_to(ROOT)} es un enlace o pasa por uno. No se escribe ahí.")


def unlock(path):
    """Permite borrar algo que en macOS está bloqueado. No toca otras marcas: algunas son del sistema."""
    details = os.lstat(path)
    flags, locks = getattr(details, "st_flags", 0), stat.UF_IMMUTABLE | stat.UF_APPEND
    if flags & locks:
        os.chflags(path, flags & ~locks, follow_symlinks=False)
    if stat.S_ISDIR(details.st_mode):
        os.chmod(path, 0o700)


def discard(folder):
    """Borra una carpeta de trabajo. No usa la limpieza de tempfile: ante un permiso, sigue los enlaces."""
    unlock(folder)
    for base, folders, names in os.walk(folder):
        for name in folders + names:
            with contextlib.suppress(OSError):  # rmtree puede con rutas más largas, e informa lo que no se borre
                unlock(os.path.join(base, name))
    shutil.rmtree(folder)


@contextlib.contextmanager
def workspace():
    """Carpeta temporal dentro del proyecto. Se borra siempre al salir."""
    base = in_state(".work")
    reject_links(base)
    base.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=base))
    try:
        yield folder
    finally:
        with contextlib.suppress(OSError):  # lo que quede se limpia en la próxima escritura
            discard(folder)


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
        ("core.bigFileThreshold", "8m"),  # lo más grande se procesa por partes, no en memoria
    ):
        git(store, "config", key, value)
    return store


def find_origin(repository, commit, folder):
    """Etiqueta o rama que publica el commit. GitHub también entrega los de cualquier fork."""
    store = open_store(repository, folder / "history")
    # Se corta en bytes: un nombre puede llevar caracteres que Python toma como fin de línea.
    for line in git(store, "ls-remote", "--tags", "origin").split(b"\n"):
        oid, _, ref = line.partition(b"\t")
        if oid == commit.encode():
            return "etiqueta " + shown(ref[len(b"refs/tags/"):].decode("utf-8", "replace").replace("^{}", ""))
    git(store, "fetch", "-q", "--no-tags", "--filter=tree:0", "origin", "+HEAD:refs/heads/main")
    if commit in git(store, "rev-list", "refs/heads/main").decode().split():
        return "rama principal"
    raise Stop(f"{commit[:7]} no es una etiqueta ni está en la rama principal de {repository}. "
               "Puede venir de un fork.")


def fetch_commit(repository, ref, folder):
    """Trae un commit, o el último de una rama, y la lista de sus archivos sin su contenido."""
    store = open_store(repository, folder / "store")
    try:
        git(store, "fetch", "-q", "--depth", "1", "--no-tags", "--filter=blob:none", "origin", ref)
        commit = git(store, "rev-parse", "--verify", "FETCH_HEAD^{commit}").decode().strip()
        if COMMIT.fullmatch(ref) and commit != ref:
            raise Stop("no es un commit")
    except Stop as error:
        # GitHub pide usuario cuando el repositorio no existe o es privado.
        gone = "terminal prompts disabled" in str(error)
        raise Stop(f"No se pudo descargar {ref[:7] if COMMIT.fullmatch(ref) else ref} de {repository}. "
                   + ("El repositorio no existe o dejó de ser público." if gone else str(error)))
    return store, commit


def fetch_files(store, commit, path="", license_file=None):
    """{ruta: (permiso, contenido)} de una carpeta del commit, con su licencia si vive afuera."""
    prefix = path.encode() + b"/" if path else b""
    chosen = {}
    wanted = [path, *([license_file] if license_file else [])] if path else []
    for entry in git(store, "ls-tree", "-r", "-z", "--full-tree", commit, "--", *wanted).split(b"\0"):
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
        if len(chosen) == FILE_LIMIT:
            raise Stop(f"Son más de {FILE_LIMIT} archivos.")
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
        store, commit = fetch_commit(repository, commit, folder)
        return fetch_files(store, commit, path, license_file)


def check_paths(paths):
    """Rechaza rutas que saldrían de la carpeta, engañarían al leerlas o chocarían en macOS."""
    seen = {}
    for path in paths:
        parts = path.split("/")
        if len(path) > PATH_LIMIT or len(parts) > DEPTH_LIMIT:
            raise Stop(f"Ruta demasiado larga: {path[:60]!r}…")
        if any(part in ("", ".", "..") or part.casefold() == ".git" for part in parts):
            raise Stop(f"Ruta no permitida: {path!r}")
        if "\\" in path or any(unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") for c in path):
            raise Stop(f"Ruta con caracteres no permitidos: {path!r}")
        for size in range(1, len(parts) + 1):
            is_file = size == len(parts)
            prefix = "/".join(parts[:size])
            key = unicodedata.normalize("NFC", unicodedata.normalize("NFC", prefix).casefold())
            if key in seen and (is_file or seen[key] != (prefix, is_file)):
                raise Stop(f"Rutas que chocan al ignorar mayúsculas o acentos: {seen[key][0]!r} y {prefix!r}")
            seen[key] = (prefix, is_file)
    if sum(len(path.encode()) + 70 for path in paths) > READ_LIMIT:  # una línea del manifiesto por ruta
        raise Stop("La lista de archivos es demasiado larga: su manifiesto no se podría leer.")


# --- Huella -------------------------------------------------------------------

def digests(files):
    """{ruta: (permiso, SHA-256)} a partir del contenido en memoria."""
    return {path: (mode, hashlib.sha256(content).hexdigest()) for path, (mode, content) in files.items()}


def scan(folder):
    """Lo mismo que digests, desde el disco. Lo que el script no pudo haber escrito nunca calza."""
    found = {}

    def fail(error):
        raise error

    for base, folders, names in os.walk(folder, onerror=fail):
        if base != os.fspath(folder) and not folders and set(names) <= {IGNORED}:
            found[os.path.relpath(base, folder) + "/"] = ("vacía", "-")
        for name in names + [name for name in folders if os.path.islink(os.path.join(base, name))]:
            path = os.path.join(base, name)
            mode = os.lstat(path).st_mode
            relative = os.path.relpath(path, folder)
            # Un salto de línea en el nombre imitaría la línea de otro archivo en el manifiesto.
            if not stat.S_ISREG(mode) or "\n" in relative:
                found[relative] = ("especial", "-")
            elif name != IGNORED:
                permission = "755" if mode & stat.S_IXUSR else "644"
                if mode & 0o7022:  # escritura para otros, setuid, setgid o sticky
                    permission = f"{stat.S_IMODE(mode):o}"
                digest = hashlib.sha256()
                with open(path, "rb") as file:
                    for block in iter(lambda: file.read(READ_LIMIT), b""):
                        digest.update(block)
                found[relative] = (permission, digest.hexdigest())
    return found


def manifest(entries):
    ordered = sorted(entries.items(), key=lambda item: item[0].encode("utf-8", "surrogateescape"))
    return "".join(f"{digest} {mode} {path}\n" for path, (mode, digest) in ordered)


def fingerprint(entries):
    return hashlib.sha256(manifest(entries).encode("utf-8", "surrogateescape")).hexdigest()


def kilobytes(files):
    return -(-sum(len(content) for _, content in files.values()) // 1024)


def write_files(files, folder):
    """Escribe en una carpeta vacía. `xb` impide pisar un archivo o seguir un enlace."""
    for path, (mode, content) in files.items():
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "xb") as file:
            file.write(content)
        target.chmod(int(mode, 8))


# --- Catálogo -----------------------------------------------------------------

def limited(content, name):
    if len(content) > READ_LIMIT:
        raise Stop(f"{name}: pesa más de {READ_LIMIT // 1024 // 1024} MB", 1)
    return content


def read_bytes(path):
    """Contenido de un archivo común, o None si no existe. Uno especial podría no terminar nunca."""
    name = path.relative_to(ROOT) if ROOT in path.parents else path
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise Stop(f"{name}: no es un archivo común", 1)
        with open(path, "rb") as file:
            return limited(file.read(READ_LIMIT + 1), name)
    except FileNotFoundError:
        return None


def unique_keys(pairs):
    keys = repeated(key for key, _ in pairs)
    if keys:
        raise ValueError(f"clave repetida: {', '.join(map(shown, keys))}")
    return dict(pairs)


def parse_json(content, name):
    """Un JSON ilegible o con claves repetidas detiene el comando."""
    try:
        value = json.loads(content.decode("utf-8"), object_pairs_hook=unique_keys)
    except (ValueError, RecursionError) as error:
        raise Stop(f"{name}: JSON inválido ({error})", 1)
    if not isinstance(value, dict):
        raise Stop(f"{name}: debe ser un objeto JSON", 1)
    return value


def load_json(path):
    name, content = path.relative_to(ROOT).as_posix(), read_bytes(path)
    if content is None:
        raise Stop(f"{name}: no existe", 1)
    return parse_json(content, name)


def read_catalog(content=None):
    """El catálogo del proyecto, o uno recibido, si este script conoce su formato."""
    catalog = load_json(in_state("catalog.json")) if content is None else parse_json(content, "catalog.json")
    schema = catalog.get("schema")
    if type(schema) is not int or schema < 1:
        raise Stop("catalog.json: falta schema o no es un número", 1)
    if schema > SCHEMA:
        raise Stop(f"catalog.json usa el formato {schema} y este script conoce hasta el {SCHEMA}: actualiza la base", 1)
    return catalog


def counted(problems):
    return f"{len(problems)} incumplimiento{'' if len(problems) == 1 else 's'}"


def load_catalog(reviews=True):
    """El catálogo ya comprobado: lo que sigue puede confiar en su forma. Sin `reviews`, no mira los análisis."""
    catalog = read_catalog()
    problems = list(check_catalog(catalog, stored_review if reviews else lambda file: None, reviews and is_base()))
    if problems:
        raise Stop(f"El catálogo tiene {counted(problems)}. Revisa el detalle con validate.", 1)
    return catalog


def load_settings():
    return load_json(in_claude("settings.json")) if in_claude("settings.json").exists() else {}


def read_selection():
    """{skill: commit} que eligió el proyecto, sin compararlo con el catálogo."""
    path = in_state("selection.json")
    if read_text(path) is None:
        return {}
    content = load_json(path)
    selected = content.get("skills")
    if content.get("schema") != SCHEMA or not isinstance(selected, dict):
        raise Stop("selection.json: formato desconocido", 1)
    return selected


def load_selection(catalog):
    """La selección, si todo lo que nombra está en el catálogo."""
    selected, skills = read_selection(), by_name(catalog)
    for name, commit in selected.items():
        if name not in skills:
            raise Stop(f"selection.json: {name!r} no está en el catálogo", 1)
        if skills[name]["status"] != "excluded" and not find_version(skills[name], commit):
            raise Stop(f"selection.json: {name} pide el commit {commit!r}, que no está en el catálogo. "
                       f"Trae el catálogo vigente con refresh, o quítala con remove {name} y vuelve a instalarla.", 1)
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
    try:  # desde Python 3.11, fromisoformat acepta otras formas
        return (isinstance(value, str) and bool(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value))
                and bool(datetime.date.fromisoformat(value)))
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


def check_skill(skill, names, read, required):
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
            yield from check_review(skill["excluded"]["review"], name, read, required)
        return
    if "excluded" in skill:
        yield f"{name}: trae excluded y no está excluida"
    if not versions:
        yield f"{name}: no tiene versiones"
    current = [index for index, version in enumerate(versions) if version["status"] == "current"]
    if len(current) > 1:
        yield f"{name}: tiene más de una versión vigente"
    elif current and current != [0]:
        yield f"{name}: la versión vigente debe ser la primera de la lista"
    for commit in repeated(version["commit"] for version in versions):
        yield f"{name}: el commit {commit[:7]} está repetido"
    for version in versions:
        yield from check_version(skill, version, read, required)


def check_version(skill, version, read, required):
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
        origin, number = download["from"], download["version"]
        if not (NPM_VERSION.fullmatch(number) if "npm" in origin.casefold()
                else FULL_VERSION.match(number) or SHORT_VERSIONS.search(origin)):
            yield (f"{where}: {download['name']} {download['version']} no lleva los tres números de una versión. "
                   "En npm y otros registros, eso es un rango")
    for key, value in version["settings"].items():
        if not isinstance(value, str) or not (key + value).isprintable():
            yield f"{where}: el ajuste {key!r} debe ser un texto sin caracteres de control"
    if version["status"] == "retired":
        yield from check_shape(version.get("retired"), {"date": "date", "reason": str}, f"{where}.retired")
    if version["review"] != f"reviews/{name}-{commit[:7]}.md":
        yield f"{where}: review debe ser reviews/{name}-{commit[:7]}.md"
        return
    yield from check_review(version["review"], name, read, required, version)


def stored_review(file):
    return read_text(in_state(file))


def check_review(file, name, read, required, version=None):
    """El análisis respalda exactamente esa versión, y sus hallazgos graves están aceptados."""
    if not re.fullmatch(rf"reviews/{re.escape(name)}-[0-9a-f]{{7}}\.md", file):
        yield f"{name}: {file} no es una ruta de análisis válida"
        return
    text = read(file)
    if text is None:
        if required:
            yield f"{file}: no existe"
        return
    declared = re.findall(r"^- \*\*(Skill|Commit|Huella)\*\*: *(\S+) *$", text, re.M)
    expected = [("Skill", name)]
    if version:
        expected += [("Commit", version["commit"]), ("Huella", version["fingerprint"])]
    for label, value in expected:
        if [found for key, found in declared if key == label] != [value]:
            yield f"{file}: {label} no coincide con la ficha"

    findings, sections = read_findings(text)
    if [read for _, read in sections] != [True]:
        titles = ", ".join(repr(title[:60]) for title, _ in sections[:3]) or "ninguna"
        yield f"{file}: debe tener una sola sección '## Hallazgos', y las que parecen serlo son: {titles}"
    for finding in repeated(finding for finding, _ in findings):
        yield f"{file}: {finding} está repetido"
    for finding, severity in findings:
        if not re.fullmatch(r"[A-Za-z]+[0-9]+", finding):
            yield f"{file}: en Hallazgos solo va su tabla, con Id como H1, y dice {finding[:60]!r}"
        elif severity not in ("grave", "media", "baja"):
            yield f"{file}: {finding} tiene una gravedad desconocida, {severity.capitalize()}"
    if version and version["status"] != "retired":
        severe = {finding for finding, severity in findings if severity == "grave"}
        accepted = {risk["finding"] for risk in version["accepted_risks"]}
        for finding in sorted(severe - accepted):
            yield f"{file}: {finding} es grave y la ficha no lo acepta en accepted_risks"
        for finding in sorted(accepted - severe):
            yield f"{name}: acepta {finding}, que no es un hallazgo grave de su análisis"


def read_findings(text):
    """[(identificador, gravedad)] de la tabla, y [(título, si se leyó)] de cada sección que parece de hallazgos.

    Ahí solo va la tabla: toda otra línea cuenta como fila mal escrita. Así, lo que una persona lee como
    un hallazgo no puede pasar inadvertido. No interpreta HTML ni lo escrito en otras secciones.
    """
    found, sections, inside = [], [], False
    text = re.sub(r"\A---\r?\n(?:[\w -]+:.*\n)+---\r?\n", "\n", text)  # encabezado YAML
    lines = re.split(r"\r\n?|\n", text)  # y no splitlines, que corta en más caracteres que Markdown
    for line, following in zip(lines, [*lines[1:], ""]):
        heading = re.match(r" {0,3}##?[ \t]", line)
        if heading:
            inside = line.strip("# \t").casefold() == "hallazgos"
        # Bajo una lista o una tabla, `---` es una línea divisoria.
        underlined = (re.fullmatch(r"[\s>]*(-+|=+)\s*", following)
                      and not re.match(r"[\s>]*([-*+]\s|\d+[.)]\s|\|)", line))
        if "hallazgos" in line.casefold() and (underlined or re.match(r"[\s>]*(#|<h[1-6])", line, re.I)):
            sections.append((line.strip(), bool(heading and inside)))
        if inside and not heading and line.strip():
            cells = [cell.strip(" \t*`") for cell in line.strip().strip("|").split("|")]
            title = [cell.casefold() for cell in cells[:2]] == ["id", "gravedad"]
            if not title and not all(re.fullmatch(":?-+:?", cell) for cell in cells):
                found.append((cells[0], cells[1].casefold() if len(cells) > 1 else ""))
    return found, sections


def settings_gaps(skill, version, settings):
    """(sección, clave, valor) de lo que falta en settings.json para esa versión."""
    env, overrides = settings.get("env"), settings.get("skillOverrides")
    for key, value in version["settings"].items():
        if not isinstance(env, dict) or env.get(key) != value:
            yield "env", key, value
    if skill["activation"] == "command":
        if not isinstance(overrides, dict) or overrides.get(skill["name"]) != COMMAND_ONLY:
            yield "skillOverrides", skill["name"], COMMAND_ONLY


def check_catalog(catalog, read=stored_review, required=True):
    """Todo incumplimiento. `read` entrega el texto de un análisis, o None si no existe.

    Solo un proyecto tolera que falten, porque se leen en la base. Uno que está se comprueba igual.
    """
    yield from check_shape(catalog, CATALOG, "catalog.json")
    skills = catalog.get("skills")
    if not isinstance(skills, list):
        return
    names = [skill.get("name") for skill in skills if isinstance(skill, dict)]
    names = [name for name in names if isinstance(name, str)]
    for name in repeated(names):
        yield f"{name}: nombre repetido"
    for index, skill in enumerate(skills):
        label = skill.get("name") if isinstance(skill, dict) else None
        problems = list(check_shape(skill, SKILL, label if isinstance(label, str) and label else f"skills[{index}]"))
        yield from problems
        if problems:
            continue
        yield from check_skill(skill, set(names), read, required)


# --- Proyecto -----------------------------------------------------------------

ABSENT, FOREIGN, MODIFIED, INTACT = "faltante", "ajena", "modificada", "intacta"


def folder_of(name):
    return in_claude("skills", name)


def record_of(name):
    """Manifiesto local. Que exista indica que la carpeta la instaló este script."""
    return in_state("installed", f"{name}.manifest")


def content_of(path):
    """Huella de lo que hay en esa ruta, o None si no hay nada. Sirve para notar si cambia."""
    if not os.path.lexists(path):
        return None
    if path.is_symlink() or not path.is_dir():
        info = os.lstat(path)
        return f"especial {info.st_ino} {info.st_mtime_ns}"
    return fingerprint(scan(path))


def local_state(skill, commit):
    """(estado, versión, huella) de lo que hay en el disco. Decide el contenido, no el manifiesto local.

    Si dos versiones tienen el mismo contenido, se toma la del commit pedido.
    """
    folder = folder_of(skill["name"])
    if not os.path.lexists(folder):
        return ABSENT, None, None
    if not record_of(skill["name"]).is_file():
        return FOREIGN, None, None
    found = content_of(folder)
    same = [version for version in skill["versions"] if version["fingerprint"] == found]
    if not same:
        return MODIFIED, None, found
    return INTACT, next((version for version in same if version["commit"] == commit), same[0]), found


# --- Escritura ----------------------------------------------------------------

@contextlib.contextmanager
def exclusive():
    """Una escritura a la vez. Al entrar repone lo que dejó una ejecución cortada de golpe."""
    import fcntl  # solo aquí, para que los comandos de lectura no dependan de él

    work = in_state(".work")
    previous = work / "previous"
    reject_links(in_claude("skills"), in_state("installed"), work, previous, work / "lock")
    work.mkdir(parents=True, exist_ok=True)
    if os.path.lexists(work / "lock") and not (work / "lock").is_file():
        raise Stop(f"{(work / 'lock').relative_to(ROOT)} no es un archivo común. Bórralo y repite el comando.")
    with open(work / "lock", "a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop("Hay otra ejecución en curso. Espera a que termine y repite el comando.")
        for kept in list(previous.iterdir()) if previous.is_dir() else ():
            # Solo lo que instaló el script: la carpeta de trabajo podría venir en una copia ajena.
            ours = NAME.fullmatch(kept.name) and record_of(kept.name).is_file()
            if ours and not os.path.lexists(folder_of(kept.name)):
                in_claude("skills").mkdir(exist_ok=True)
                os.replace(kept, folder_of(kept.name))
                print(f"{kept.name}: se repuso la copia que dejó una ejecución interrumpida.")
        for rest in list(work.iterdir()):
            if rest.is_dir() and not rest.is_symlink():
                try:
                    discard(rest)
                except OSError as error:
                    raise Stop(f"No se pudo borrar {shown(str(rest.relative_to(ROOT)))}: {error.strerror}. "
                               "Bórrala y repite el comando.")
            elif rest.name != "lock":
                rest.unlink()
        yield


def read_text(path, errors="strict"):
    """Texto tal cual, sin convertir saltos de línea. None si el archivo no existe.

    Con `surrogateescape` lee también uno dañado, y write_text lo escribe igual.
    """
    if path.is_symlink():
        raise Stop(f"{path.relative_to(ROOT)} es un enlace. Reemplázalo por un archivo.", 1)
    content = read_bytes(path)
    try:
        return None if content is None else content.decode("utf-8", errors)
    except UnicodeDecodeError:
        raise Stop(f"{path.relative_to(ROOT)} no está en UTF-8.", 1)


def write_text(path, text, mode=0o644):
    """Reemplaza un archivo de una vez. Sin texto, lo borra."""
    if text is None:
        with contextlib.suppress(FileNotFoundError):
            path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = in_state(".work", "text")
    temporary.unlink(missing_ok=True)  # el de una escritura que falló puede ser de solo lectura
    temporary.write_bytes(text.encode("utf-8", "surrogateescape"))
    temporary.chmod(mode)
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


class Changes:
    """Cambios en el disco que se deshacen, del último al primero, si algo falla."""

    kept = False  # si algo de este comando ya quedó hecho: una interrupción posterior no lo deshace
    told = False  # si ya se dijo que algo no volvió: una interrupción posterior no debe negarlo

    def __init__(self):
        self.undo, self.lost, self.stuck = [], [], set()

    def __enter__(self):
        self.earlier, Changes.kept = Changes.kept, True
        return self

    def __exit__(self, kind, *_):
        if not kind:
            return
        interrupted = issubclass(kind, KeyboardInterrupt)
        try:
            self.restore()
        except KeyboardInterrupt:  # llegó mientras deshacía. No llega otra: solo cuenta la primera señal
            interrupted = True
            self.restore()
        Changes.kept = self.earlier
        lost = ", ".join(dict.fromkeys(str(path.relative_to(ROOT)) for path in self.lost))
        message = f"No se pudo dejar como estaba: {lost}" if lost else ""
        if interrupted:
            raise KeyboardInterrupt(message) from None
        if message:
            Changes.told = True
            print(message)

    def restore(self):
        """Deshace lo pendiente. Si se corta, se puede repetir: cada paso sale de la lista cuando termina.

        Que un archivo no se pueda reponer no impide reponer los demás. La carpeta o el registro de una skill sí
        detiene lo que falta de ella y los archivos compartidos: sin su registro pasaría por propia, y ningún
        comando la tocaría.
        """
        while self.undo:
            path, changed, back, skill, chained = self.undo[-1]
            if not (skill in self.stuck if skill else self.stuck):
                with contextlib.suppress(OSError, Stop):
                    back()
            try:
                pending = changed()
            except (OSError, Stop):
                pending = True
            if pending:
                self.lost.append(path)
                self.stuck.update([skill] if chained else [])
            self.undo.pop()

    def text(self, path, text, skill=None):
        before = read_text(path, "surrogateescape")
        if text == before:
            return
        mode = 0o644 if before is None else stat.S_IMODE(path.stat().st_mode)

        def changed():
            return read_text(path, "surrogateescape") != before

        def back():
            if changed():  # si no alcanzó a cambiar, no hay nada que reponer
                write_text(path, before, mode)
        self.undo.append((path, changed, back, skill, False))
        write_text(path, text)

    def swap(self, path, copy, text, skill):
        """Como `text`, para uno que no se puede leer. `copy` es otro nombre del mismo archivo: es el que vuelve."""
        os.link(path, copy, follow_symlinks=False)
        before = path.lstat()

        def changed():
            return not (os.path.lexists(path) and os.path.samestat(path.lstat(), before))

        def back():
            if changed():
                os.replace(copy, path)
        self.undo.append((path, changed, back, skill, False))
        write_text(path, text)

    def move(self, source, target, skill, chained=True):
        def changed():
            return os.path.lexists(target) and not os.path.lexists(source)

        def back():
            if changed():
                os.replace(target, source)
        path = folder_of(source.name) if in_state(".work") in source.parents else source
        self.undo.append((path, changed, back, skill, chained))
        os.replace(source, target)


def apply_changes(skills, before, selection, seen):
    """Cambia skills instaladas, su manifiesto, la exclusión de git y la selección.

    `skills` es {nombre: archivos}, o None para quitarla. `before` y `seen` son la selección y la huella de
    cada carpeta al armar el plan: si cambiaron, no se tocan. Si algo falla, todo vuelve a como estaba.
    """
    ignore, chosen = in_claude("skills", ".gitignore"), in_state("selection.json")
    reject_links(in_claude("skills"), in_state("installed"), in_state(".work", "previous"))  # pudo cambiar al preguntar
    if read_selection() != before:
        raise Stop("selection.json cambió mientras se preparaba el cambio. No se tocó: repite el comando.")

    def ignored():
        """Lo elegido y lo instalado, para que git no lo vea en ningún momento. Nunca una carpeta propia."""
        names = {path.stem for path in in_state("installed").glob("*.manifest")}
        names.update(name for name in selection if not os.path.lexists(folder_of(name)))
        return {name for name in names if NAME.fullmatch(name)}

    with workspace() as folder:
        new, old, previous = folder / "new", folder / "old", in_state(".work", "previous")
        for path in (new, old, previous, in_claude("skills")):
            path.mkdir(exist_ok=True)
        for name, files in skills.items():
            if files is not None:
                (new / name).mkdir()
                write_files(files, new / name)
                if scan(new / name) != digests(files):
                    raise Stop("Lo escrito en el disco no coincide con lo descargado.")
        with Changes() as change:
            change.text(ignore, ignore_text(read_text(ignore), ignored() | set(skills)))
            for name, files in skills.items():
                if files is not None:
                    record, aside, text = record_of(name), old / f"{name}.manifest", manifest(digests(files))
                    try:
                        read_text(record)
                    except (Stop, OSError):  # dañado, enorme, sin permiso, un enlace o una carpeta
                        if record.is_dir():
                            change.move(record, aside, name)
                        else:
                            change.swap(record, aside, text, name)
                    change.text(record, text, name)
                if os.path.lexists(folder_of(name)):
                    # Si no vuelve, queda en previous y la repone la próxima ejecución, que exige su registro.
                    change.move(folder_of(name), previous / name, name, chained=False)
                if content_of(previous / name) != seen[name]:
                    raise Stop(f".claude/skills/{name} cambió mientras se preparaba el cambio. "
                               "No se tocó: repite el comando.")
                if files is not None:
                    change.move(new / name, folder_of(name), name)
            content = {"schema": SCHEMA, "skills": dict(sorted(selection.items()))}
            change.text(chosen, json.dumps(content, indent=2) + "\n" if selection else None)
            # Lo que sale de previous ya no se repone: se borra con la carpeta temporal.
            for name, files in skills.items():
                if os.path.lexists(previous / name):
                    change.move(previous / name, old / name, name)
            for record in sorted(in_state("installed").glob("*.manifest")):
                # También si alguien borró la carpeta: una propia que la reemplace no debe pasar por instalada.
                # Si su copia quedó en previous, la próxima ejecución la repone y necesita el registro.
                if NAME.fullmatch(record.stem) and not any(
                        os.path.lexists(place) for place in (folder_of(record.stem), previous / record.stem)):
                    change.move(record, old / record.name, record.stem, chained=record.stem in skills)
            change.text(ignore, ignore_text(read_text(ignore), ignored()))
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
            plugin = shown(plugin)
            yield (f"ya la tienes en el plugin {plugin}. Si la instalas, cargan las dos: /{name} y /{plugin}:{name}."
                   + (" La del plugin puede activarse sola: usarla solo con su comando no rige para plugins."
                      if skill["activation"] == "command" else ""))


# --- Presentación -------------------------------------------------------------

def show_date(value):
    return "-".join(reversed(value.split("-")))


def weight(version):
    return f"{version['size_kb']:,} KB".replace(",", ".")


def sentence(text):
    return text.rstrip(".") + "."


def status(version):
    if version["status"] == "retired":
        return f"retirada el {show_date(version['retired']['date'])}. {sentence(version['retired']['reason'])}"
    return {"current": "vigente", "previous": "anterior"}[version["status"]]


def usage(skill):
    return f"solo con /{skill['name']}" if skill["activation"] == "command" else f"con /{skill['name']} o sola"


def requirement(entry):
    if "command" not in entry:
        return f"{entry['name']}: no comprobado"
    found = isinstance(entry["command"], str) and shutil.which(entry["command"])
    return f"{entry['name']}: " + ("encontrado, sin revisar su versión" if found else "no se encontró en esta máquina")


def base_link(catalog, file, kind="blob"):
    """Dirección en la base de un archivo del catálogo, para leerlo en un navegador."""
    source = catalog["source"]
    return f"{source['repository']}/{kind}/{source['ref']}/.claude/third-party-skills/{file}"


def about_version(catalog, version):
    """Lo que la persona debe saber de una versión antes de instalarla: {título: valor o lista}."""
    license = version["license"]
    return {
        "Peso": f"{weight(version)} en {version['files']} archivos",
        "Licencia": f"{license['id']}, en {license['file']}" + (
            ", que se agrega desde la raíz del repositorio" if license["added"] else ""),
        "Requisitos": [requirement(entry) for entry in version["requires"]],
        "Servicios externos": version["services"],
        "Puede enviar datos. Queda apagado salvo en el caso que se indica":
            [f"{entry['what']}. Destino: {entry['to']}. Caso: {entry['enable']}" for entry in version["sends"]],
        "Descarga al usarse, sin que se haya analizado por dentro":
            [f"{entry['name']} {entry['version']}, desde {entry['from']}" for entry in version["downloads"]],
        "Exige en settings.json": [f"{key}={value}" for key, value in version["settings"].items()],
        "Riesgos graves que la base aceptó":
            [f"{risk['finding']}: {risk['reason']}" for risk in version["accepted_risks"]],
        "Análisis": base_link(catalog, version["review"]),
    }


def about_skill(skill):
    return {
        "Repositorio": skill["repository"],
        "Se usa": usage(skill),
        "Avisos": skill["notes"],
        "Se apoya en": skill["related"],
        "Cita y no está en el catálogo": skill["not_included"],
    }


def card(catalog, skill, version):
    for title, value in {**about_skill(skill), **about_version(catalog, version)}.items():
        if isinstance(value, str):
            yield f"{title}: {value}"
        elif value:
            yield f"{title}:"
            yield from (f"  - {entry}" for entry in value)


def differences(before, after):
    """Una línea por cada dato que cambia entre dos descripciones."""
    def flat(value):
        return (value if isinstance(value, str) else "; ".join(value)) or "nada"

    for title in after:
        if before[title] != after[title]:
            yield f"{title}: {flat(before[title])} → {flat(after[title])}"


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
    catalog = load_catalog()
    skill = by_name(catalog).get(options.skill)
    if not skill:
        raise Stop(f"{options.skill} no está en el catálogo. Los nombres se ven con list.", 1)
    print(f"{skill['name']}: {skill['purpose']}")
    if skill["status"] == "excluded":
        excluded = skill["excluded"]
        print(f"Repositorio: {skill['repository']}")
        print(f"Estado: excluida el {show_date(excluded['date'])}. {excluded['reason']}")
        print(f"Análisis: {base_link(catalog, excluded['review'])}")
        return 0
    for index, version in enumerate(skill["versions"]):
        state = status(version)
        if index:
            print(f"Otra versión: {version['label']}, {version['commit']}, {state}\n"
                  f"  Análisis: {base_link(catalog, version['review'])}")
            continue
        print(f"Versión: {version['label']}, {state}")
        print(f"Commit: {version['commit']}")
        print(f"Carpeta: {version['path'] or 'raíz del repositorio'}")
        print(f"Huella: {version['fingerprint']}")
        print(f"Aprobada: {show_date(version['approved'])}")
        print("\n".join(card(catalog, skill, version)))
    return 0


# --- Instalación --------------------------------------------------------------

NOTHING_CHOSEN = "Este proyecto no tiene skills elegidas. Míralas con list e instala con install <skill>."
SHARE = "Versiona los cambios de .claude/third-party-skills/selection.json y .claude/skills/.gitignore."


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


def missing_settings(versions, settings):
    """Lo que falta en settings.json para esas (skill, versión), listo para copiar. Vacío si nada falta."""
    gaps = {}
    for skill, version in versions:
        for section, key, value in settings_gaps(skill, version, settings):
            gaps.setdefault(section, {})[key] = value
    return json.dumps(gaps, indent=2, ensure_ascii=False) if gaps else ""


def check_settings(versions, settings):
    """El script no cambia la configuración: muestra lo que falta y se detiene."""
    missing = missing_settings(versions, settings)
    if missing:
        raise Stop(f"a .claude/settings.json le falta esto. Agrégalo y repite el comando:\n{missing}", 1)


def download(skill, version):
    license = version["license"]
    files = fetch_skill(skill["repository"], version["commit"], version["path"],
                        license["file"] if license["added"] else None)
    if fingerprint(digests(files)) != version["fingerprint"]:
        raise Stop("la huella de lo descargado no coincide con el catálogo. No se instaló.")
    if (len(files), kilobytes(files)) != (version["files"], version["size_kb"]):
        raise Stop(f"lo descargado no coincide con el peso de la ficha: son {len(files)} archivos y "
                   f"{kilobytes(files)} KB. No se instaló.")
    return files


def newer_notice(skill, version):
    current = current_version(skill)
    if current and current["commit"] != version["commit"]:
        return f" Hay una más nueva, {current['label']}: se cambia con update {skill['name']}."
    return ""


def version_to_install(skill, commit):
    """La que fija la selección o, si es nueva en el proyecto, la vigente."""
    if skill["status"] == "excluded":
        raise Stop(f"está excluida. {sentence(skill['excluded']['reason'])}", 1)
    version = find_version(skill, commit) if commit else current_version(skill) or skill["versions"][0]
    if version["status"] == "retired":
        raise Stop(f"{version['label']}, {status(version)}", 1)
    return version


def install(options):
    with exclusive():
        catalog = load_catalog()
        selection, settings, skills = load_selection(catalog), load_settings(), by_name(catalog)
        names = options.skills or list(selection)
        if options.all:
            names = [skill["name"] for skill in catalog["skills"] if current_version(skill)]
        if not names:
            print(NOTHING_CHOSEN)
            return 0

        codes, plan, seen = [], [], {}
        for name in dict.fromkeys(names):
            try:
                if name not in skills:
                    raise Stop("no está en el catálogo. Los nombres se ven con list.", 1)
                skill = skills[name]
                version = version_to_install(skill, selection.get(name))
                state, found, seen[name] = local_state(skill, version["commit"])
                if state == FOREIGN:
                    raise Stop(f"ya existe .claude/skills/{name} y no la instaló este script. No se toca.", 1)
                if state == MODIFIED:
                    raise Stop("tiene cambios locales. No se toca. Míralos con verify.", 1)
                check_settings([(skill, version)], settings)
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

        plan, gone = [item for item in plan if item[0]["name"] not in omitted or item[0]["name"] not in selection], {}
        if any(not ready and skill["name"] not in omitted for skill, _, _, ready in plan):
            gone, offered = compare_with_base(catalog, selection, options.source), []
            for item in plan:
                name, reason = item[0]["name"], gone.get((item[0]["name"], item[1]["commit"]))
                if reason:
                    print(f"{name}: no se instala. {reason}")
                    codes.append(1)
                else:
                    offered.append(item)
            plan = offered
        if not plan:
            return worst(codes)
        chosen = {*selection, *(skill["name"] for skill, *_ in plan)}
        for skill, version, found, ready in plan:
            name = skill["name"]
            if name in omitted or ready:
                print(f"\n{name} {version['label']}: solo se agrega a la selección del proyecto.")
                continue
            print(f"\n{name} {version['label']}: {sentence(skill['purpose'])}{newer_notice(skill, version)}")
            if found:
                print(f"  Reemplaza a {found['label']}, que está intacta.")
            print("\n".join(f"  {line}" for line in card(catalog, skill, version)))
            missing, offer = [related for related in skill["related"] if related not in chosen], []
            for related in missing:
                with contextlib.suppress(Stop):
                    if (related, version_to_install(skills[related], None)["commit"]) not in gone:
                        offer.append(related)
            if offer:
                print(f"  Falta en tu selección: {', '.join(offer)}. Para sumarla: install {' '.join(offer)}")
            if len(offer) < len(missing):
                print(f"  Falta en tu selección: {', '.join(name for name in missing if name not in offer)}. "
                      "Hoy no se puede instalar: está retirada o excluida.")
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
                apply_changes(changes, selection, updated, seen)
                selection = updated
                print(f"{name}: {'agregada a la selección' if only_selection else 'instalada'}, {version['label']}.")
            except (Stop, OSError) as error:
                print(f"{name}: {error}")
                codes.append(error.code if isinstance(error, Stop) else 2)
        if selection != before:
            print(SHARE)
        return worst(codes)


# --- Verificación ---------------------------------------------------------------

def altered_files(skill):
    """Qué cambió en una skill instalada, según su manifiesto local si todavía es confiable."""
    folder, record = folder_of(skill["name"]), read_text(record_of(skill["name"])) or ""
    if folder.is_symlink() or not folder.is_dir():
        yield "su carpeta se reemplazó por un enlace o un archivo"
        return
    known = {version["fingerprint"] for version in skill["versions"]}
    lines = [line.split(" ", 2) for line in record.split("\n")[:-1]]
    if hashlib.sha256(record.encode()).hexdigest() not in known or any(len(line) != 3 for line in lines):
        yield "su registro local no calza con el catálogo: no se puede decir qué archivos cambiaron"
        return
    before = {path: (mode, digest) for digest, mode, path in lines}
    after = scan(folder)
    for path in sorted({*before, *after}):
        if before.get(path) == after.get(path):
            continue
        change = ("sobra" if path not in before else "falta" if path not in after
                  else "cambió" if before[path][1] != after[path][1] else "cambió su permiso")
        yield f"{change}: {shown(path)}"


def classify(skill, commit, plugins):
    """(estado, detalles, código) de una skill elegida. Rige la primera condición que calce."""
    name = skill["name"]
    if skill["status"] == "excluded":
        return "retirada", [sentence(skill["excluded"]["reason"]), f"Quítala con remove {name}."], 1
    version, current = find_version(skill, commit), current_version(skill)
    state, found, _ = local_state(skill, commit)
    for used in (version, found):
        if used and used["status"] == "retired":
            fix = f"Cámbiala con update {name} o quítala" if current else "Quítala"
            return "retirada", [f"{used['label']}, {status(used)}", f"{fix} con remove {name}."], 1
    if state == ABSENT:
        reasons = list(duplicates(skill, plugins()))
        if reasons:
            return "omitida por duplicado", reasons, 0
        return "faltante", ["Instálala con install." + (
            " Plugins: no comprobado, no se pudieron consultar." if plugins() is None else "")], 1
    if state == FOREIGN:
        return "faltante", [f"Ya existe .claude/skills/{name} y no la instaló este script."], 1
    newer = [f"Hay una más nueva, {current['label']}."] if current and current["commit"] != commit else []
    if state == MODIFIED:
        return "modificada", [*altered_files(skill), *newer], 1
    if found["fingerprint"] != version["fingerprint"]:
        return "desactualizada", [f"Está {found['label']} y el proyecto pide {version['label']}. "
                                  "Cámbiala con install.", *newer], 1
    if newer:
        return "desactualizada", [f"Está {version['label']} y la vigente es {current['label']}. "
                                  f"Cámbiala con update {name}."], 1
    return f"conforme, {version['label']}", [], 0


def verify(options):
    catalog = load_catalog()
    selection, skills, codes = load_selection(catalog), by_name(catalog), []
    print(f"Catálogo del {show_date(catalog['updated'])}. La versión vigente es la de esa fecha.\n")

    @functools.lru_cache(None)
    def plugins():  # tarda más que todo lo demás: solo si falta alguna skill
        return active_plugins()

    for name, commit in selection.items():
        state, details, code = classify(skills[name], commit, plugins)
        print("\n    ".join([f"{name}: {state}", *details]))
        codes.append(code)
    for record in sorted(in_state("installed").glob("*.manifest")):
        name = shown(record.stem)
        if record.stem not in selection and os.path.lexists(folder_of(record.stem)):
            print(f"{name}: instalada fuera de la selección\n    Súmala con install {name} o quítala con remove {name}.")
            codes.append(1)
    if not codes:
        print(NOTHING_CHOSEN)

    versions = [(skills[name], find_version(skills[name], commit)) for name, commit in selection.items()]
    missing = missing_settings([(skill, version) for skill, version in versions
                                if version and version["status"] != "retired"], load_settings())
    if missing:
        print(f"\nA .claude/settings.json le falta esto:\n{missing}")
        codes.append(1)
    return worst(codes)


# --- Cambios de lo instalado ------------------------------------------------------

def update(options):
    with exclusive():
        catalog = load_catalog()
        selection, settings, skills = load_selection(catalog), load_settings(), by_name(catalog)
        names, now = list(dict.fromkeys(options.skills or selection)), {}
        if not names:
            print(NOTHING_CHOSEN)
            return 0

        def together(name):
            """Las elegidas que comparten una variable: con otro valor, las demás dejarían de funcionar."""
            def keys(member):
                versions = (find_version(skills[member], selection[member]), current_version(skills[member]))
                return {key for version in versions if version for key in version["settings"]}

            group, pending = {name}, [name]
            while pending:
                shared = keys(pending.pop())
                more = [other for other in selection if other not in group and current_version(skills[other])
                        and shared & keys(other)]
                group.update(more)
                pending += more
            return sorted(group)

        def step(name, asked):
            """(skill, versión nueva, estado, si se reemplaza su carpeta). None si no hay nada que cambiar."""
            skill = skills[name]
            try:
                target = version_to_install(skill, None)
            except Stop as stop:
                raise Stop(f"{name}: {stop} Quítala con remove {name}.", 1)
            state, found, now[name] = local_state(skill, target["commit"])
            if state == MODIFIED and not (options.discard_changes and name in names):
                raise Stop(f"{name}: tiene cambios locales. Míralos con verify. Para perderlos, nómbrala en el "
                           "comando y agrega --discard-changes."
                           + (f" Se actualiza junto con {asked}, porque comparten una variable."
                              if name != asked else ""), 1)
            replace = state == MODIFIED or (state == INTACT and found["fingerprint"] != target["fingerprint"])
            if not replace and selection[name] == target["commit"]:
                return None
            return skill, target, state, replace

        codes, plan, seen = [], [], set()
        for name in names:
            if name in seen:
                continue
            try:
                if name not in selection:
                    raise Stop(f"{name}: no está en la selección del proyecto. Se suma con install {name}.", 1)
                group = together(name)
                seen.update(group)
                steps = [item for item in (step(member, name) for member in group) if item]
                if not steps:
                    print(f"{name}: ya pide la versión vigente, {current_version(skills[name])['label']}.")
                    continue
                try:
                    check_settings([(skill, target) for skill, target, *_ in steps], settings)
                except Stop as stop:
                    raise Stop(f"{', '.join(skill['name'] for skill, *_ in steps)}: {stop}", 1)
                plan.append(steps)
            except Stop as stop:
                print(stop)
                codes.append(stop.code)
        if plan:
            gone, offered = compare_with_base(catalog, selection, options.source), []
            for steps in plan:
                lost = {skill["name"]: gone[skill["name"], target["commit"]] for skill, target, *_ in steps
                        if (skill["name"], target["commit"]) in gone}
                if not lost:
                    offered.append(steps)
                    continue
                codes.append(1)
                for name in (skill["name"] for skill, *_ in steps):
                    print(f"{name}: no se actualiza" + (f". {lost[name]}" if name in lost else
                          f", porque comparte una variable con {', '.join(lost)}."))
            plan = offered
        if not plan:
            return worst(codes)

        for steps in plan:
            if len(steps) > 1:
                print(f"\nSe actualizan juntas, porque comparten una variable: "
                      f"{', '.join(skill['name'] for skill, *_ in steps)}")
            for skill, target, state, replace in steps:
                name, chosen = skill["name"], find_version(skill, selection[skill["name"]])
                before = local_state(skill, chosen["commit"])[1] if replace and state == INTACT else chosen
                print(f"\n{name}: {before['label']} → {target['label']}")
                if state == MODIFIED:
                    print("  Se pierden sus cambios locales. Míralos con verify.")
                elif state != INTACT:
                    print("  No está instalada en esta máquina: solo cambia la selección.")
                elif not replace:
                    print("  Su contenido no cambia: solo se actualiza la selección.")
                for line in differences(about_version(catalog, before), about_version(catalog, target)):
                    print(f"  {line}")
        if not confirmed(options):
            return worst([*codes, 3])

        print()
        before = selection
        for steps in plan:
            label = ", ".join(f"{skill['name']} {target['label']}" for skill, target, *_ in steps)
            try:
                files = {skill["name"]: download(skill, target) for skill, target, _, replace in steps if replace}
                updated = {**selection, **{skill["name"]: target["commit"] for skill, target, *_ in steps}}
                apply_changes(files, selection, updated, now)
                selection = updated
                print(f"Actualizado: {label}.")
            except (Stop, OSError) as error:
                print(f"{label}: {error}")
                codes.append(error.code if isinstance(error, Stop) else 2)
        if selection != before:
            print(SHARE)
        return worst(codes)


def remove(options):
    with exclusive():
        # La selección se lee sin exigir que calce con el catálogo: quitar una skill también la repara.
        skills, selection = by_name(load_catalog()), read_selection()
        codes, plan, seen = [], {}, {}
        for name in dict.fromkeys(options.skills):
            valid = bool(NAME.fullmatch(name))  # el nombre es parte de una ruta que se borra
            if name not in selection and not (valid and record_of(name).is_file()):
                print(f"{name}: no está instalada ni en la selección del proyecto.")
                codes.append(1)
                continue
            skill = skills.get(name) or {"name": name, "versions": []}
            state, _, seen[name] = local_state(skill, selection.get(name)) if valid else (ABSENT, None, None)
            if state == MODIFIED and not options.discard_changes:
                print(f"{name}: su contenido no calza con el catálogo, puede tener cambios locales. "
                      f"Para perderlos, usa remove {name} --discard-changes.")
                codes.append(1)
                continue
            plan[name] = state
        if not plan:
            return worst(codes)

        rest = {name: commit for name, commit in selection.items() if name not in plan}
        for name, state in plan.items():
            detail = {INTACT: f"se borra .claude/skills/{name}",
                      MODIFIED: f"se borra .claude/skills/{name}, con sus cambios locales",
                      FOREIGN: f"la carpeta .claude/skills/{name} no la instaló este script y no se toca",
                      ABSENT: "no está instalada en esta máquina"}[state]
            print(f"{name}: {detail}." + (" Sale de la selección del proyecto." if name in selection else ""))
            for other in rest:
                if name in skills.get(other, {}).get("related", ()):
                    print(f"  Aviso: {other} se apoya en ella.")
        if not confirmed(options):
            return worst([*codes, 3])
        apply_changes({name: None for name, state in plan.items() if NAME.fullmatch(name) and state != FOREIGN},
                      selection, rest, seen)
        print(f"\nQuitada: {', '.join(plan)}." + (f"\n{SHARE}" if rest != selection else ""))
        return worst(codes)


# --- Catálogo de la base ----------------------------------------------------------

def read_base(source):
    """Función que lee un archivo del catálogo de otra copia de la base, o None si falta, y de dónde salió."""
    inside = ".claude/third-party-skills"
    if source and not REPOSITORY.fullmatch(source):
        folder = Path(os.path.expanduser(source)) / inside
        if "://" in source or not (folder / "catalog.json").is_file():
            raise Stop(f"{source} no es una copia de la base: debe ser una carpeta con {inside}/catalog.json, "
                       "o una dirección https://github.com/<dueño>/<repo>.")
        return (lambda file: read_bytes(folder / file)), source
    repository, ref = source, "HEAD"
    if not source:
        try:
            base = load_json(in_state("catalog.json")).get("source")
            problems = list(check_shape(base, CATALOG["source"], "catalog.json.source"))
        except Stop as stop:
            problems = [stop]
        if problems:
            raise Stop(f"No se sabe cuál es la base: {shown(str(problems[0]))}. Indícala con --from.", 1)
        repository, ref = base["repository"], f"refs/heads/{base['ref']}"
    with workspace() as folder:
        store, commit = fetch_commit(repository, ref, folder)
        files = fetch_files(store, commit, inside)
    return (lambda file: limited(files[file][1], file) if file in files else None), f"{repository}, commit {commit[:7]}"


def catalog_differences(old, new, selection):
    """Qué cambia para la persona al pasar de un catálogo a otro."""
    before, after = by_name(old), by_name(new)

    def chosen(name, commit=None):
        return " Está en tu selección." if name in selection and commit in (None, selection[name]) else ""

    def version_facts(version):
        return {**about_version(new, version), "Nombre de la versión": version["label"],
                "Carpeta": version["path"] or "raíz", "Huella": version["fingerprint"],
                "Aprobada": show_date(version["approved"])}

    if old["source"] != new["source"]:
        yield "Dirección de la base: " + " → ".join("{repository}, {ref}".format(**each["source"]) for each in (old, new))
    for name, skill in after.items():
        current = current_version(skill)
        if name not in before:
            yield f"{name}: skill nueva. {sentence(skill['purpose'])}"
            if current:
                yield f"  {current['label']}, {weight(current)}, licencia {current['license']['id']}"
            continue
        if before[name] == skill:
            continue
        lines = [f"{name}: {line}" for line in differences(
            {**about_skill(before[name]), "Para qué sirve": before[name]["purpose"]},
            {**about_skill(skill), "Para qué sirve": skill["purpose"]})]
        if skill["status"] != before[name]["status"]:
            lines.append(f"{name}: " + (f"excluida. {sentence(skill['excluded']['reason'])}{chosen(name)}"
                                        if skill["status"] == "excluded" else "vuelve a estar disponible."))
        for version in skill["versions"]:
            label, known = f"{name} {version['label']}", find_version(before[name], version["commit"])
            if not known:
                lines.append(f"{label}: versión nueva, {sentence(status(version))}")
                reference = current_version(before[name])
                if version is current and reference:
                    lines += [f"  {line}" for line in differences(about_version(new, reference),
                                                                  about_version(new, version))]
                continue
            if status(version) != status(known):
                lines.append(f"{label}: {status(known)} → {sentence(status(version))}{chosen(name, version['commit'])}")
            lines += [f"{label}: {line}" for line in differences(version_facts(known), version_facts(version))]
        lines += [f"{name} {version['label']}: la base no tiene esta versión y se perderá su ficha."
                  f"{chosen(name, version['commit'])}"
                  for version in before[name]["versions"] if not find_version(skill, version["commit"])]
        yield from lines or [f"{name}: cambian datos menores de su ficha."]
    for name in before:
        if name not in after:
            yield f"{name}: la base no la tiene y se perderá su ficha.{chosen(name)}"


def cited_reviews(catalog):
    """Los análisis de un catálogo ya comprobado: refresh reescribe y borra estas rutas."""
    return {entry["review"] for skill in catalog["skills"]
            for entry in ([skill["excluded"]] if skill["status"] == "excluded" else skill["versions"])}


def receive_base(source, outcome):
    """(catálogo, su contenido, lector de análisis, origen) de otra copia de la base, ya comprobada."""
    read, origin = read_base(source)
    content = read("catalog.json")
    if content is None:
        raise Stop(f"{origin} no tiene .claude/third-party-skills/catalog.json.")
    catalog = read_catalog(content)

    @functools.lru_cache(None)
    def received(file):
        content = read(file)
        try:
            return None if content is None else content.decode("utf-8")
        except UnicodeDecodeError:
            raise Stop(f"{file} de la base no está en UTF-8.", 1)

    problems = list(check_catalog(catalog, received))
    if problems:
        raise Stop(f"El catálogo de la base no es válido. {outcome}:\n" + "\n".join(map(shown, problems)), 1)
    return catalog, content, received, origin


def compare_with_base(catalog, selection, source):
    """{(skill, commit): motivo} de lo que la base ya no ofrece. Se detiene si una ficha no coincide.

    Un proyecto no tiene los análisis: sin esto, nada delataría una ficha alterada. Se compara cada
    versión, y no solo las pedidas. Que la base tenga otras versiones o textos no es una diferencia.
    """
    if is_base() and not source:
        print("Catálogo comparado con la base: esta copia")
        return {}
    outcome = "No se instaló nada"
    try:
        base, _, received, origin = receive_base(source, outcome)
    except (Stop, OSError) as error:
        message = str(error) if outcome in str(error) else f"{sentence(str(error))} {outcome}."
        raise Stop(message + ("" if source else "\nPara comparar con otra copia de la base, como tu clon, "
                                                "agrega --from <carpeta>."), getattr(error, "code", 2))
    gone, problems, skills = {}, [], by_name(base)
    for skill in catalog["skills"]:
        name, chosen = skill["name"], skill["name"] in selection
        known = skills.get(name)
        for version in skill["versions"]:
            commit = version["commit"]
            if known and known["status"] == "excluded":
                gone[name, commit] = (
                    f"La base la excluyó el {show_date(known['excluded']['date'])}. "
                    f"{sentence(known['excluded']['reason'])} Trae el catálogo con refresh"
                    f"{' y quítala con remove' if chosen else ''}.")
                continue
            approved = find_version(known, commit) if known else None
            if not approved:
                problems.append(f"{name} {commit[:7]}: la base no tiene esa versión")
                continue
            if approved["status"] == "retired":
                gone[name, commit] = (
                    f"La base retiró la versión {approved['label']} el {show_date(approved['retired']['date'])}. "
                    f"{sentence(approved['retired']['reason'])} Trae el catálogo con refresh y "
                    f"{'cámbiala con update' if chosen else 'repite el comando'}.")
            # Con el estado que tiene en la base: un retiro suele traer un hallazgo grave que nadie aceptó.
            problems += check_review(version["review"], name, received, True, {**version, "status": approved["status"]})
    if problems:
        raise Stop(f"El catálogo de este proyecto no coincide con la base, {origin}. {outcome}:\n"
                   + "\n".join(map(shown, problems))
                   + f"\nTráelo de nuevo con refresh{' y el mismo --from' if source else ''}.", 1)
    print(f"Catálogo comparado con la base: {origin}")
    return gone


def refresh(options):
    with exclusive():
        reject_links(in_state("reviews"))
        new, content, received, origin = receive_base(options.source, "No se cambió nada")
        base, cited = is_base(), cited_reviews(new)
        try:
            old = load_catalog(reviews=base)  # en un proyecto se van a borrar: uno que no calza no impide comparar
        except Stop as stop:
            old = None
            broken = stop
        # La base guarda los que trae y no borra ninguno: hay proyectos que siguen en versiones anteriores.
        texts = {file: received(file) for file in sorted(cited)} if base else {}
        # Un proyecto los lee en la base: no guarda ninguno y borra los que copió.
        copies = [] if base else sorted(cited | (cited_reviews(old) if old else set()))

        def current(file):
            return read_text(in_state(file), "surrogateescape")  # uno dañado también se reemplaza o se borra

        copies = {file: text for file in copies for text in [current(file)] if text is not None}
        stored = {**{file: current(file) for file in (*texts, "catalog.json")}, **copies}
        rewritten = [file for file in texts if stored[file] not in (None, texts[file])]
        if old == new and not copies and all(stored[file] == text for file, text in texts.items()):
            print(f"El catálogo ya está al día. Fecha: {show_date(new['updated'])}. Base: {origin}")
            return 0

        print(f"Base: {origin}")
        if old == new:
            print(f"El catálogo no cambia. Fecha: {show_date(new['updated'])}")
        elif old:
            print(f"Catálogo del {show_date(old['updated'])} → {show_date(new['updated'])}")
            if new["updated"] < old["updated"]:
                print("Aviso: el de la base es más antiguo que el de este proyecto.")
            lines = list(catalog_differences(old, new, read_selection()))
            print("\n".join(lines or ["Cambian datos menores del catálogo, fuera de las fichas."]))
        else:
            print(f"El catálogo de este proyecto no se puede comparar y se reemplaza completo. {broken}")
        if rewritten:
            print(f"Análisis reescritos: {', '.join(rewritten)}")
        if copies:
            print("Análisis que se borrarán de .claude/third-party-skills, porque se leen en la base:")
        for file, text in copies.items():
            print(f"  - {file}" + (". La base ya no lo cita" if file not in cited else
                                   "" if text == received(file) else ". Es distinto al de la base"))
        if not confirmed(options):
            return 3
        reject_links(in_state("reviews"))  # de nuevo: pudo cambiar mientras preguntaba
        if any(current(file) != text for file, text in stored.items()):
            raise Stop("El catálogo o un análisis cambió mientras se preparaba el cambio. No se tocó: repite el comando.")

        with Changes() as change:
            # El catálogo va al final: en la base nunca cita uno que falte, y en un proyecto calza con los que queden.
            for file, text in (*texts.items(), *((file, None) for file in copies)):
                change.text(in_state(file), text)
            if old != new:
                change.text(in_state("catalog.json"), content.decode("utf-8"))
        print("\n" + " ".join((
            *(["Catálogo actualizado."] if old != new else []),
            *([f"Se borraron {len(copies)} análisis."] if copies else []),
            "La selección y las skills instaladas no cambiaron. Revísalas con verify.")))
        return 0


# --- Comandos -----------------------------------------------------------------

def checked(pattern, message):
    def convert(value):
        if not pattern.fullmatch(value):
            raise argparse.ArgumentTypeError(message)
        return value
    return convert


def add_source(command, help):
    command.add_argument("--from", dest="source", metavar="BASE", help=help,
                         type=checked(re.compile(r"(?s).+"), "está vacío: indica una carpeta o una dirección"))


def check_output(folder):
    """Claude Code podría cargar lo que quede en el proyecto o en su configuración sin revisar."""
    folder = os.path.expanduser(folder)
    if folder.startswith("~"):
        raise Stop(f"--output nombra a un usuario que no existe: {shown(folder)}. Si es una carpeta, escribe ./ antes.")
    folder = Path(folder).resolve()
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

    with exclusive():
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
    name = shown(found.group(1)) if found else "Sin información registrada"
    folder = (options.path or options.repository).rsplit("/", 1)[-1]
    licenses = [path for path in files if re.match(r"(licen[cs]e|copying)", path, re.I) and "/" not in path]

    print(f"Nombre: {name}")
    print(f"Repositorio: {options.repository}")
    print(f"Commit: {options.commit}")
    print(f"Origen: {origin}")
    print(f"Carpeta: {options.path or 'raíz del repositorio'}")
    print(f"Licencia: {', '.join(sorted(licenses)) or 'no está en la carpeta; indícala con --license'}")
    print(f"Archivos: {len(files)}")
    print(f"Peso: {kilobytes(files)} KB")
    print(f"Huella: {fingerprint(entries)}")
    if name != folder:
        print(f"Aviso: SKILL.md se llama {name} y su carpeta, {folder}. La ficha exige que coincidan.")
    loaded = sorted(path for path in files if LOADED_FILES.search(path))
    if loaded:
        print(f"Aviso: Claude Code puede cargar estos archivos como instrucciones: {', '.join(loaded)}")
    return 0


def validate(options):
    catalog, base, absent = read_catalog(), is_base(), set()

    def read(file):
        text = stored_review(file)
        if text is None:
            absent.add(file)
        return text

    problems = list(check_catalog(catalog, read, required=base))
    if not problems:
        settings = load_settings()
        problems = [f"settings.json: {section}.{key} debe ser {value!r}, por {skill['name']}"
                    for skill in catalog["skills"] if current_version(skill)
                    for section, key, value in settings_gaps(skill, current_version(skill), settings)]
    for problem in problems:
        print(shown(problem))
    if base:
        print("Esta copia es la base: se exige un análisis por versión y por skill excluida.")
    else:
        print("Esta copia es un proyecto: los análisis se leen en la base.")
        if absent:
            known = not list(check_shape(catalog.get("source"), CATALOG["source"], "source"))
            place = f", en {base_link(catalog, 'reviews', 'tree')}" if known else ""
            print(f"Sin comprobar: {len(absent)} análisis{place}")
    print(f"No conforme: {counted(problems)}" if problems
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
    add_source(command, "compara el catálogo con esa copia de la base: carpeta o dirección")
    command.add_argument("--yes", action="store_true", help="aplica sin preguntar")
    command.set_defaults(run=install)

    command = commands.add_parser("verify", allow_abbrev=False, help="compara lo instalado con el catálogo")
    command.set_defaults(run=verify)

    command = commands.add_parser("update", allow_abbrev=False, help="lleva las elegidas a la versión vigente")
    command.add_argument("skills", nargs="*", metavar="skill")
    command.add_argument("--discard-changes", action="store_true", help="permite perder cambios locales")
    add_source(command, "compara el catálogo con esa copia de la base: carpeta o dirección")
    command.add_argument("--yes", action="store_true", help="aplica sin preguntar")
    command.set_defaults(run=update)

    command = commands.add_parser("remove", allow_abbrev=False,
                                  help="borra las instaladas y las saca de la selección")
    command.add_argument("skills", nargs="+", metavar="skill")
    command.add_argument("--discard-changes", action="store_true", help="permite perder cambios locales")
    command.add_argument("--yes", action="store_true", help="aplica sin preguntar")
    command.set_defaults(run=remove)

    command = commands.add_parser("refresh", allow_abbrev=False, help="trae el catálogo vigente de la base")
    add_source(command, "otra copia de la base: carpeta o dirección")
    command.add_argument("--yes", action="store_true", help="aplica sin preguntar")
    command.set_defaults(run=refresh)

    command = commands.add_parser("measure", allow_abbrev=False,
                                  help="calcula archivos, peso y huella para armar una ficha")
    command.add_argument("repository", metavar="repositorio",
                         type=checked(REPOSITORY, "debe ser https://github.com/<dueño>/<repo>"))
    command.add_argument("commit", type=checked(COMMIT, "debe ser un commit de 40 caracteres"))
    command.add_argument("--path", default="", metavar="CARPETA", help="carpeta de la skill en el repositorio")
    command.add_argument("--license", metavar="ARCHIVO", help="licencia de la raíz, si la carpeta no la trae")
    command.add_argument("--output", metavar="CARPETA", help="deja el contenido en una carpeta vacía",
                         type=checked(re.compile(r"(?s).+"), "está vacío: indica una carpeta"))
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
    Changes.kept = Changes.told = False
    try:
        return options.run(options)
    except Stop as stop:
        print(stop)
        return stop.code
    except KeyboardInterrupt as stop:
        undone = "" if Changes.told else "Lo que estaba a medias quedó como antes."
        print(f"Interrumpido. {str(stop) or undone}".rstrip())
        if Changes.kept:
            print("Lo que ya había terminado sigue hecho. Si falta algo, repite el comando.")
    except OSError as error:
        print(f"No se pudo completar: {error}")
    return 2


def stop_once_on_signals():
    """Cerrar la terminal o pedirle que termine equivale a Ctrl-C: corta a Git y deshace.

    Solo cuenta la primera señal, para que otra no corte la limpieza: al cerrar, zsh envía dos.
    """
    numbers = [getattr(signal, name) for name in ("SIGINT", "SIGTERM", "SIGHUP") if hasattr(signal, name)]

    def stop(*_):
        for number in numbers:
            signal.signal(number, lambda *_: None)  # con SIG_IGN, Python reclama por una que ya llegó
        raise KeyboardInterrupt

    for number in numbers:
        if signal.getsignal(number) != signal.SIG_IGN:
            signal.signal(number, stop)


if __name__ == "__main__":
    stop_once_on_signals()
    code = 2
    try:
        code = main()
        sys.stdout.flush()
    except OSError:  # se cerró la terminal, o el programa que leía la salida
        for output in (sys.stdout, sys.stderr):
            os.dup2(os.open(os.devnull, os.O_WRONLY), output.fileno())
    sys.exit(code)
