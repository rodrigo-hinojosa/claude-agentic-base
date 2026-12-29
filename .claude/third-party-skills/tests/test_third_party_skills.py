"""Pruebas de third-party-skills.py, sin red.

    python3 -m unittest discover -s .claude/third-party-skills/tests -v

Los repositorios de origen son locales. La dirección y el protocolo se reemplazan
en memoria: el script no tiene ninguna opción para descargar desde otro sitio.
"""
import contextlib
import copy
import fcntl
import hashlib
import importlib.util
import io
import json
import os
import random
import resource
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
import tracemalloc
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "third-party-skills.py"

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("third_party_skills", SCRIPT)
tps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tps)

REPOSITORY = "https://github.com/acme/skills"
SKILL = "---\nname: alpha\ndescription: Prueba\n---\n\nTexto.\n"
GIT_ENV = {
    **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Prueba", "GIT_AUTHOR_EMAIL": "prueba@example.com",
    "GIT_COMMITTER_NAME": "Prueba", "GIT_COMMITTER_EMAIL": "prueba@example.com",
}


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


class Origin:
    """Repositorio de Git local que hace de origen."""

    def __init__(self, folder):
        self.folder = folder
        folder.mkdir(parents=True)
        self.git("init", "-q", "-b", "main")
        for key in ("allowFilter", "allowAnySHA1InWant"):
            self.git("config", f"uploadpack.{key}", "true")

    def git(self, *args, data=None):
        result = subprocess.run(["git", *args], cwd=self.folder, env=GIT_ENV, input=data,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        return result.stdout.decode().strip()

    def commit(self, files=None, remove=()):
        for name in remove:
            (self.folder / name).unlink()
        for name, content in (files or {}).items():
            content, mode = content if isinstance(content, tuple) else (content, 0o644)
            path = self.folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode())
            path.chmod(mode)
        self.git("add", "-A", "-f")
        return self.seal()

    def seal(self):
        self.git("commit", "-q", "--allow-empty", "-m", "prueba")
        return self.git("rev-parse", "HEAD")

    def stage(self, mode, name, content="x"):
        """Agrega una entrada que el disco no admitiría, sin pasar por él."""
        oid = self.git("hash-object", "-w", "--stdin", data=content.encode())
        self.git("update-index", "--add", "--cacheinfo", f"{mode},{oid},{name}")


class Case(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.temporary = Path(temporary.name).resolve()
        self.project = self.temporary / "project"
        self.state = self.project / ".claude" / "third-party-skills"
        (self.state / "reviews").mkdir(parents=True)
        (self.state / "tests").mkdir()
        (self.state / "tests/test_x.py").touch()  # así se reconoce la base
        self.origin = Origin(self.temporary / "origin")
        self.patch("ROOT", self.project)
        self.patch("PROTOCOL", "file")
        self.patch("clone_url", lambda repository: self.origin.folder.as_uri())
        self.config = self.temporary / "config"
        self.plugins = self.temporary / "plugins.json"
        self.plugins.write_text("[]")
        program = self.temporary / "bin" / "claude"
        program.parent.mkdir()
        program.write_text(f'#!/bin/sh\n[ "$*" = "plugin list --json" ] && cat "{self.plugins}"\n')
        program.chmod(0o755)
        for patcher in (mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.config),
                                                     "PATH": f"{program.parent}{os.pathsep}{os.environ['PATH']}"}),
                        mock.patch("sys.stdin", io.StringIO())):
            patcher.start()
            self.addCleanup(patcher.stop)

    def patch(self, name, value):
        patcher = mock.patch.object(tps, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_script(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            try:
                code = tps.main([str(arg) for arg in args])
            except SystemExit as stop:
                code = stop.code
        return code, output.getvalue()

    def expect(self, code, *args, text=()):
        actual, output = self.run_script(*args)
        self.assertEqual(actual, code, output)
        for fragment in (text,) if isinstance(text, str) else text:
            self.assertIn(fragment, output)
        return output


class Fingerprint(unittest.TestCase):
    FILES = {"SKILL.md": ("644", b"a"), "bin/run": ("755", b"b")}

    def fingerprint(self, files):
        return tps.fingerprint(tps.digests(files))

    def test_manifest_format(self):
        files = {"b": ("644", b"1"), "B": ("755", b"2"), "\u00e1": ("644", b"3"), "a/z": ("644", b"4")}
        expected = "".join(f"{sha(content)} {mode} {name}\n" for content, mode, name in (
            ("2", "755", "B"), ("4", "644", "a/z"), ("1", "644", "b"), ("3", "644", "\u00e1")))
        self.assertEqual(tps.manifest(tps.digests(files)), expected)
        self.assertEqual(self.fingerprint(files), sha(expected))

    def test_every_change_alters_it(self):
        original = self.fingerprint(self.FILES)
        self.assertEqual(original, self.fingerprint(dict(reversed(list(self.FILES.items())))))
        changes = {
            "contenido": {**self.FILES, "SKILL.md": ("644", b"A")},
            "permiso": {**self.FILES, "bin/run": ("644", b"b")},
            "alta": {**self.FILES, "nuevo": ("644", b"")},
            "baja": {"SKILL.md": ("644", b"a")},
            "nombre": {"SKILL.md": ("644", b"a"), "bin/Run": ("755", b"b")},
        }
        for change, files in changes.items():
            with self.subTest(change):
                self.assertNotEqual(original, self.fingerprint(files))


class Paths(unittest.TestCase):
    def test_accepts_normal_names(self):
        tps.check_paths(["SKILL.md", "docs/gu\u00eda r\u00e1pida.md", ".gitignore", "a/.github/x", "a/b", "a/c"])

    def test_rejects_unsafe(self):
        for path in ("/etc/x", "../x", "a/../x", "a/./x", "a//x", "", ".git/config", "a/.GIT/x",
                     "a\nb", "a\u200bb", "a\\b", "a/"):
            with self.subTest(repr(path)), self.assertRaises(tps.Stop):
                tps.check_paths([path])

    def test_rejects_collisions(self):
        for pair in (("a.md", "A.md"), ("Docs/a", "docs/b"), ("x", "X/y"), ("\u00e1", "a\u0301"), ("a", "a")):
            with self.subTest(pair), self.assertRaises(tps.Stop):
                tps.check_paths(pair)

    def test_has_a_limit(self):
        """Guarda cada carpeta de cada ruta: una muy profunda pediría gigabytes."""
        long = "a" * 280
        for name, paths in (("profunda", ["a/" * 40 + "x"]), ("larga", ["a" * 400]),
                            ("su manifiesto no se podría leer", [f"{n:04}{long}" for n in range(3000)])):
            with self.subTest(name), self.assertRaises(tps.Stop) as caught:
                tps.check_paths(paths)
            self.assertLess(len(str(caught.exception)), 200)


class Download(Case):
    def files(self, commit, path="alpha", license_file=None):
        return tps.fetch_skill(REPOSITORY, commit, path, license_file)

    def test_takes_only_the_folder_at_that_commit(self):
        first = self.origin.commit({"alpha/SKILL.md": SKILL, "alpha/run.sh": ("echo 1\n", 0o755),
                                    "alpha/.DS_Store": "x", "alphabet/otro": "no", "LICENSE": "MIT"})
        self.origin.commit({"alpha/SKILL.md": SKILL + "cambio"})
        self.assertEqual(self.files(first), {"SKILL.md": ("644", SKILL.encode()), "run.sh": ("755", b"echo 1\n")})
        self.assertEqual(self.files(first, license_file="LICENSE")["LICENSE"], ("644", b"MIT"))
        self.assertIn("alpha/SKILL.md", self.files(first, path=""))
        self.assertEqual(list((self.state / ".work").iterdir()), [])

    def test_content_is_not_converted(self):
        commit = self.origin.commit({".gitattributes": "* text eol=crlf ident\n", "alpha/SKILL.md": SKILL,
                                     "alpha/id": "$Id$\nuno\n"})
        self.assertEqual(self.files(commit)["id"][1], b"$Id$\nuno\n")

    def test_ignores_personal_git_configuration(self):
        commit = self.origin.commit({"alpha/SKILL.md": SKILL})
        home = self.temporary / "home"
        home.mkdir()
        (home / ".gitconfig").write_text('[url "file:///no-existe/"]\n\tinsteadOf = file:///\n')
        with mock.patch.dict(os.environ, {"HOME": str(home), "GIT_CONFIG_GLOBAL": str(home / ".gitconfig"),
                                          "GIT_DIR": str(home)}):
            self.assertIn("SKILL.md", self.files(commit))

    def test_fails_without_leftovers(self):
        commit = self.origin.commit({"alpha/SKILL.md": SKILL, "alpha/LICENSE": "a", "LICENSE": "b"})
        for reason, args in {
            "commit inexistente": ("0" * 40, "alpha", None),
            "carpeta inexistente": (commit, "beta", None),
            "licencia inexistente": (commit, "alpha", "COPYING"),
            "licencia repetida": (commit, "alpha", "LICENSE"),
        }.items():
            with self.subTest(reason), self.assertRaises(tps.Stop) as caught:
                self.files(*args)
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(list((self.state / ".work").iterdir()), [])

    def test_rejects_links_submodules_and_collisions(self):
        for reason, mode, name in (("enlace", "120000", "alpha/enlace"), ("choque", "100644", "alpha/skill.md")):
            with self.subTest(reason):
                self.origin.commit({"alpha/SKILL.md": SKILL})
                self.origin.stage(mode, name)
                with self.assertRaises(tps.Stop):
                    self.files(self.origin.seal())
        self.origin.git("rm", "-q", "--cached", "-r", ".")
        commit = self.origin.commit({"alpha/SKILL.md": SKILL})
        self.origin.git("update-index", "--add", "--cacheinfo", f"160000,{commit},alpha/sub")
        with self.assertRaises(tps.Stop):
            self.files(self.origin.seal())

    def test_explains_a_missing_repository(self):
        real = tps.git

        def without_repository(folder, *args, **options):
            if args[0] == "fetch":
                raise tps.Stop("Git respondió: could not read Username: terminal prompts disabled")
            return real(folder, *args, **options)

        self.patch("git", without_repository)
        with self.assertRaises(tps.Stop) as caught:
            self.files("0" * 40)
        self.assertIn("no existe o dejó de ser público", str(caught.exception))

    def test_only_reads_what_was_asked(self):
        """Un árbol que se repite a sí mismo se expande a millones de rutas con pocos objetos."""
        def tree(*entries):
            return self.origin.git("mktree", data="".join(f"{kind} {oid}\t{name}\n" for kind, oid, name in entries).encode())

        blob = self.origin.git("hash-object", "-w", "--stdin", data=b"x")
        level = tree(*(("100644 blob", blob, f"f{n}") for n in range(10)))
        for _ in range(3):
            level = tree(*(("040000 tree", level, f"d{n}") for n in range(10)))
        commit = self.origin.git("commit-tree", "-m", "x", tree(
            ("040000 tree", tree(("100644 blob", blob, "SKILL.md")), "alpha"), ("040000 tree", level, "otra")))
        self.origin.git("update-ref", "refs/heads/main", commit)
        self.patch("OUTPUT_LIMIT", 50_000)
        self.assertEqual(list(self.files(commit)), ["SKILL.md"])
        with self.assertRaises(tps.Stop) as caught:
            self.files(commit, "otra")
        self.assertIn("Git se cortó: devolvió más de", str(caught.exception))

    def test_a_short_answer_over_the_limit_is_not_cut(self):
        self.patch("OUTPUT_LIMIT", 5)
        with self.assertRaises(tps.Stop) as caught:
            tps.git(self.temporary, "version")
        self.assertIn("Git se cortó: devolvió más de", str(caught.exception))

    def test_git_does_not_see_the_personal_folder(self):
        """Ahí puede haber credenciales que Git enviaría sin avisar."""
        program = self.temporary / "own" / "git"
        program.parent.mkdir()
        program.write_text('#!/bin/sh\nprintf %s "$HOME"\n')
        program.chmod(0o755)
        with mock.patch.dict(os.environ, {"PATH": f"{program.parent}{os.pathsep}{os.environ['PATH']}"}):
            self.assertEqual(tps.git(self.temporary, "status"), os.devnull.encode())

    def replace_git(self, script):
        """Pone otro programa en el lugar de Git. Devuelve el entorno que lo encuentra."""
        program = self.temporary / "other" / "git"
        program.parent.mkdir()
        program.write_text(f"#!/bin/sh\n{script}\n")
        program.chmod(0o755)
        return {"PATH": f"{program.parent}{os.pathsep}{os.environ['PATH']}"}

    def test_git_has_a_time_limit(self):
        self.patch("TIME_LIMIT", 0.2)
        with mock.patch.dict(os.environ, self.replace_git("exec sleep 20")):
            with self.assertRaises(tps.Stop) as caught:
                tps.git(self.temporary, "status")
        self.assertIn("Git se cortó: tardó más de", str(caught.exception))

    def test_git_cannot_fill_the_disk(self):
        self.patch("OUTPUT_LIMIT", 50_000)
        with mock.patch.dict(os.environ, self.replace_git(self.FILL)):
            with self.assertRaises(tps.Stop) as caught:
                tps.git(self.temporary, "status")
        self.assertIn("Git se cortó: un archivo pasó de 48 KB", str(caught.exception))
        self.assertLessEqual((self.temporary / "big").stat().st_size, 50_000)

    def test_a_cut_inside_git_is_explained_too(self):
        """El tope puede alcanzar a un programa que abrió Git, y entonces Git termina con un error propio."""
        noise = random.Random(1)
        commit = self.origin.commit({f"alpha/{n}": "".join(noise.choices("abcdefghijklmnop0123456789", k=60_000))
                                     for n in range(6)})
        self.patch("OUTPUT_LIMIT", 100_000)
        with self.assertRaises(tps.Stop) as caught:
            self.files(commit)
        self.assertIn("Git se cortó: un archivo pasó de 97 KB", str(caught.exception))

    def test_a_skill_has_a_limit_of_files(self):
        commit = self.origin.commit({f"alpha/{n}": "x" for n in range(5)})
        self.patch("FILE_LIMIT", 4)
        with self.assertRaises(tps.Stop) as caught:
            self.files(commit)
        self.assertIn("más de 4 archivos", str(caught.exception))

    def test_an_interruption_never_leaves_git_running(self):
        real, started = subprocess.Popen, []

        def popen(*args, **options):
            started.append(real(*args, **options))
            return started[-1]

        with mock.patch.dict(os.environ, self.replace_git("exec sleep 20")), \
                mock.patch.object(subprocess, "Popen", popen), \
                mock.patch.object(threading.Timer, "start", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                tps.git(self.temporary, "status")
        running = started[0].poll() is None
        started[0].kill()
        started[0].wait()
        self.assertFalse(running)

    def own_script(self):
        """Una copia del script en el proyecto, para ejecutarla como otro proceso."""
        script = self.project / ".claude/scripts/third-party-skills.py"
        script.parent.mkdir()
        shutil.copy(SCRIPT, script)
        return str(script)

    FILL = "printf '%200000s' x > big || exit 1"

    def test_a_lower_limit_of_the_system_is_respected(self):
        result = subprocess.run([sys.executable, self.own_script(), "measure", REPOSITORY, "a" * 40],
                                env={**os.environ, **self.replace_git(self.FILL)}, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT,
                                preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (102_400, 102_400)))
        self.assertEqual(result.returncode, 2, result.stdout.decode())
        self.assertIn("Git se cortó: un archivo pasó de 100 KB", result.stdout.decode())

    def test_reading_does_not_need_modules_of_the_system(self):
        with mock.patch.dict(sys.modules, {"resource": None, "fcntl": None}):
            spec.loader.exec_module(importlib.util.module_from_spec(spec))

    def test_only_the_first_signal_counts(self):
        """zsh envía dos al cerrar la terminal: la segunda cortaría la limpieza."""
        numbers = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
        for number in numbers:
            self.addCleanup(signal.signal, number, signal.getsignal(number))
        tps.stop_once_on_signals()
        with self.assertRaises(KeyboardInterrupt):
            signal.raise_signal(signal.SIGHUP)
        for number in numbers:
            signal.raise_signal(number)

    def test_closing_the_terminal_stops_git_too(self):
        script = self.own_script()
        note = self.temporary / "pid"
        env = {**os.environ, **self.replace_git(f'echo $$ > "{note}.new"; mv "{note}.new" "{note}"; exec sleep 20')}
        for numbers in ((signal.SIGTERM, signal.SIGTERM), (signal.SIGHUP, signal.SIGHUP),
                        (signal.SIGHUP, signal.SIGTERM), (signal.SIGINT, signal.SIGTERM)):
            with self.subTest([number.name for number in numbers]):
                with contextlib.suppress(FileNotFoundError):
                    note.unlink()
                process = subprocess.Popen([sys.executable, script, "measure", REPOSITORY, "a" * 40], env=env,
                                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
                limit = time.monotonic() + 10
                while not note.exists() and time.monotonic() < limit:
                    time.sleep(0.02)
                child = int(note.read_text())
                # Detenido, las dos lo encuentran a la vez al continuar.
                for number in (signal.SIGSTOP, *numbers, signal.SIGCONT):
                    process.send_signal(number)
                output = process.communicate(timeout=10)[0].decode()
                time.sleep(0.1)
                alive = subprocess.run(["ps", "-p", str(child)], stdout=subprocess.DEVNULL).returncode == 0
                if alive:
                    os.kill(child, signal.SIGKILL)
                self.assertFalse(alive, "Git sigue corriendo")
                self.assertEqual(process.returncode, 2, output)
                self.assertEqual(output, "Interrumpido. Lo que estaba a medias quedó como antes.\n")

    def test_only_https(self):
        commit = self.origin.commit({"alpha/SKILL.md": SKILL})
        self.patch("PROTOCOL", "https")
        with self.assertRaises(tps.Stop) as caught:
            self.files(commit)
        self.assertIn("not allowed", str(caught.exception))


class Measure(Case):
    def setUp(self):
        super().setUp()
        self.commit = self.origin.commit({"alpha/SKILL.md": SKILL, "alpha/run.sh": ("x" * 1500, 0o755),
                                          "LICENSE": "MIT"})
        manifest = "".join(f"{sha(content)} {mode} {name}\n" for content, mode, name in (
            ("MIT", "644", "LICENSE"), (SKILL, "644", "SKILL.md"), ("x" * 1500, "755", "run.sh")))
        self.args = ("measure", REPOSITORY, self.commit, "--path", "alpha", "--license", "LICENSE")
        self.expected = ("Nombre: alpha", "Archivos: 3", "Peso: 2 KB", f"Huella: {sha(manifest)}")

    def test_reports_the_same_twice(self):
        self.assertEqual(self.expect(0, *self.args, text=self.expected), self.expect(0, *self.args))

    def test_output_is_identical_to_the_origin(self):
        target = self.temporary / "review"
        self.expect(0, *self.args, "--output", target)
        self.assertEqual((target / "SKILL.md").read_text(), SKILL)
        self.assertTrue(os.access(target / "run.sh", os.X_OK))
        self.assertIn(f"Huella: {tps.fingerprint(tps.scan(target))}", self.expected)

    def test_output_must_be_an_empty_folder_outside_the_project(self):
        busy = self.temporary / "busy"
        busy.mkdir()
        (busy / "propio").write_text("x")
        self.expect(2, *self.args, "--output", busy, text="vacía")
        self.assertEqual([p.name for p in busy.iterdir()], ["propio"])
        targets = [self.project / ".claude/skills/alpha", self.project / "review",
                   self.temporary / ".Claude-otro/skills/alpha"]
        if (self.temporary / "PROJECT").exists():  # macOS no distingue mayúsculas
            targets.append(self.temporary / "PROJECT/review")
        for target in targets:
            self.expect(2, *self.args, "--output", target, text="fuera del proyecto")
            self.assertFalse(target.exists())

    def test_output_of_a_user_that_does_not_exist(self):
        """No es un error de Python, ni una carpeta que empieza con ~."""
        with mock.patch.object(tps, "fetch_skill", side_effect=AssertionError("no debe descargar")):
            self.expect(2, *self.args, "--output", "~nadie-con-este-nombre/x", text="--output")

    def test_an_empty_output_is_rejected(self):
        """Sin esto, terminaba bien y no dejaba nada."""
        with mock.patch.object(tps, "fetch_skill", side_effect=AssertionError("no debe descargar")):
            self.expect(2, *self.args, "--output=", text="está vacío")

    def test_rejects_what_is_not_a_fixed_origin(self):
        for args in ((REPOSITORY, "main"), (REPOSITORY, self.commit[:7]), (REPOSITORY, self.commit + "\n"),
                     ("https://skills.sh/acme/skills", self.commit), ("--upload-pack=x", self.commit),
                     (REPOSITORY + "/tree/main", self.commit), (REPOSITORY, self.commit, "--path", "../x"),
                     (REPOSITORY, self.commit, "--path", "alpha", "--license", "docs/LICENSE")):
            with self.subTest(args):
                self.expect(2, "measure", *args)

    def test_warns_when_something_does_not_add_up(self):
        self.expect(0, "measure", REPOSITORY, self.commit, "--path", "alpha", text="--license")
        commit = self.origin.commit({"beta/SKILL.md": SKILL, "gamma/x": "x"})
        self.expect(0, "measure", REPOSITORY, commit, "--path", "beta", text="alpha")
        self.expect(2, "measure", REPOSITORY, commit, "--path", "gamma", text="SKILL.md")

    def test_commit_must_belong_to_the_repository(self):
        self.expect(0, *self.args, text="Origen: rama principal")
        self.origin.git("tag", "-a", "v1", "-m", "v1")
        self.expect(0, *self.args, text="Origen: etiqueta v1")
        self.origin.commit({"alpha/SKILL.md": SKILL + "otra"})
        self.origin.git("tag", "-d", "v1")
        self.expect(0, *self.args, text="Origen: rama principal")
        # Como en GitHub: el commit de un fork se puede pedir por la dirección del original.
        self.origin.git("checkout", "-q", "-b", "fork")
        foreign = self.origin.commit({"alpha/SKILL.md": SKILL + "ajena"})
        self.origin.git("update-ref", "refs/pull/1/head", foreign)
        self.origin.git("checkout", "-q", "main")
        self.origin.git("branch", "-q", "-D", "fork")
        target = self.temporary / "review"
        self.expect(2, "measure", REPOSITORY, foreign, "--path", "alpha", "--output", target, text="fork")
        self.assertFalse(target.exists())

    def test_warns_about_files_loaded_as_instructions(self):
        commit = self.origin.commit({"alpha/docs/claude.md": "x", "alpha/.claude/settings.json": "{}"})
        self.expect(0, "measure", REPOSITORY, commit, "--path", "alpha",
                    text=("docs/claude.md", ".claude/settings.json"))

    def test_what_the_origin_names_cannot_alter_the_terminal(self):
        commit = self.origin.commit({"alpha/SKILL.md": "---\nname: alpha\x1b[8m\n---\n"})
        self.origin.git("tag", "v1\u009b8m\u202e", commit)
        output = self.expect(0, "measure", REPOSITORY, commit, "--path", "alpha", text="Origen: ")
        self.assertTrue(output.replace("\n", "").isprintable(), repr(output))

    def test_a_tag_cannot_vouch_for_another_commit(self):
        """Python corta líneas en caracteres que Git admite en el nombre de una etiqueta."""
        self.origin.git("checkout", "-q", "-b", "fork")
        foreign = self.origin.commit({"alpha/SKILL.md": SKILL + "ajena"})
        self.origin.git("update-ref", "refs/pull/1/head", foreign)
        self.origin.git("checkout", "-q", "main")
        self.origin.git("branch", "-q", "-D", "fork")
        self.origin.git("tag", f"x\u2028{foreign}", self.commit)
        self.expect(2, "measure", REPOSITORY, foreign, "--path", "alpha", text="fork")
        with open(self.origin.folder / ".git/packed-refs", "ab") as file:
            file.write(self.commit.encode() + b" refs/tags/v\xff\n")
        self.expect(0, *self.args, text="Origen: etiqueta")

    def test_waits_for_its_turn(self):
        """Una instalación simultánea borraría su carpeta temporal."""
        with tps.exclusive():
            self.expect(2, *self.args, text="otra ejecución")
        self.expect(0, *self.args)

    def test_options_cannot_be_abbreviated(self):
        self.expect(2, "measure", REPOSITORY, self.commit, "--pa", "alpha")


class Scan(Case):
    def test_sees_links_and_permissions(self):
        folder = self.temporary / "folder"
        files = {"SKILL.md": ("644", b"a"), "bin/run": ("755", b"b")}
        folder.mkdir()
        tps.write_files(files, folder)
        clean = tps.scan(folder)
        self.assertEqual(clean, tps.digests(files))
        (folder / ".DS_Store").write_text("x")
        self.assertEqual(tps.scan(folder), clean)
        (folder / "bin/run").chmod(0o655)
        self.assertNotEqual(tps.scan(folder), clean)
        (folder / "bin/run").chmod(0o755)
        (folder / "enlace").symlink_to(self.temporary)
        self.assertEqual(set(tps.scan(folder)) - set(clean), {"enlace"})
        self.assertNotIn(tps.scan(folder)["enlace"][0], ("644", "755"))


    def test_sees_every_permission_and_strange_name(self):
        folder = self.temporary / "folder"
        folder.mkdir()
        tps.write_files({"SKILL.md": ("644", b"a")}, folder)
        clean = tps.scan(folder)
        for mode in (0o664, 0o646, 0o4644, 0o2644, 0o1644):
            with self.subTest(oct(mode)):
                (folder / "SKILL.md").chmod(mode)
                if stat.S_IMODE((folder / "SKILL.md").stat().st_mode) != mode:
                    self.skipTest("el sistema no admite ese permiso en esta carpeta")
                self.assertNotEqual(tps.scan(folder), clean)
        (folder / "SKILL.md").chmod(0o644)
        (folder / "vacía").mkdir()
        self.assertNotEqual(tps.scan(folder), clean)

    def test_a_big_file_does_not_fill_the_memory(self):
        folder = self.temporary / "folder"
        folder.mkdir()
        with open(folder / "big", "wb") as file:
            file.truncate(16 * 1024 * 1024)
        tracemalloc.start()
        self.addCleanup(tracemalloc.stop)
        found = tps.scan(folder)
        self.assertLess(tracemalloc.get_traced_memory()[1], 4 * 1024 * 1024)
        self.assertEqual(found["big"][1], hashlib.sha256(bytes(16 * 1024 * 1024)).hexdigest())


class Catalogued(Case):
    """Con catálogo, análisis y configuración de prueba."""

    def skill(self, name, versions, **changes):
        return {"name": name, "purpose": "Para probar", "repository": REPOSITORY, "status": "available",
                "activation": "auto", "related": [], "not_included": [], "notes": [], "versions": versions,
                **changes}

    def version(self, name, commit, **changes):
        return {"status": "current", "commit": commit, "label": "v1", "path": f"skills/{name}",
                "license": {"id": "MIT", "file": "LICENSE", "added": True},
                "requires": [{"name": "Node.js", "command": "node"}, {"name": "Un navegador"}],
                "services": [], "sends": [], "downloads": [], "settings": {}, "files": 1, "size_kb": 1,
                "fingerprint": sha(name + commit), "review": f"reviews/{name}-{commit[:7]}.md",
                "approved": "2026-12-27", "accepted_risks": [], **changes}

    def review(self, name, commit, findings=(("H1", "Media"),), fingerprint=None):
        rows = "".join(f"| {key} | {severity} | `x` | Algo | Control |\n" for key, severity in findings)
        (self.state / f"reviews/{name}-{commit[:7]}.md").write_text(
            f"# Análisis de seguridad: {name}\n\n- **Skill**: {name}\n- **Commit**: {commit}\n"
            f"- **Huella**: {fingerprint or sha(name + commit)}\n\n## Hallazgos\n\n"
            "| Id | Gravedad | Dónde | Qué permite | Control o decisión |\n"
            f"| --- | --- | --- | --- | --- |\n{rows}\n## Qué no se revisó\n\n| Otra | Grave |\n", encoding="utf-8")

    def save(self, catalog=None, settings=None):
        (self.state / "catalog.json").write_text(json.dumps(catalog or self.catalog), encoding="utf-8")
        (self.project / ".claude/settings.json").write_text(json.dumps(settings or self.settings))


class Validate(Catalogued):
    ALPHA, BETA, OLD = "a" * 40, "b" * 40, "c" * 40

    def setUp(self):
        super().setUp()
        self.catalog = {
            "schema": 1, "updated": "2026-12-27",
            "source": {"repository": "https://github.com/acme/base", "ref": "main"},
            "skills": [
                self.skill("alpha", [self.version("alpha", self.ALPHA),
                                     self.version("alpha", self.OLD, status="previous")], activation="command"),
                self.skill("beta", [self.version("beta", self.BETA, settings={"BETA_VERSION": "1.2.0"},
                                                 downloads=[{"name": "beta", "from": "npm", "version": "1.2.0"}])],
                           related=["alpha"]),
                self.skill("gamma", [], status="excluded", excluded={
                    "reason": "Motivo", "date": "2026-12-27", "review": "reviews/gamma-ddddddd.md"}),
            ],
        }
        self.settings = {"env": {"BETA_VERSION": "1.2.0"}, "skillOverrides": {"alpha": "user-invocable-only"}}
        self.review("alpha", self.ALPHA)
        self.review("alpha", self.OLD)
        self.review("beta", self.BETA)
        self.review("gamma", "d" * 40)

    def test_valid(self):
        self.save()
        self.expect(0, "validate", text="Conforme")

    def test_each_rule(self):
        accepted = {"finding": "H9", "reason": "Motivo", "date": "2026-12-27"}
        alpha, beta = (lambda c: c["skills"][0]), (lambda c: c["skills"][1])
        first = lambda c: alpha(c)["versions"][0]
        cases = [
            ("1 esquema mayor", lambda c: c.update(schema=2), "actualiza la base"),
            ("1 esquema ausente", lambda c: c.pop("schema"), "schema"),
            ("2 nombre repetido", lambda c: beta(c).update(name="alpha"), "repetido"),
            ("2 nombre inválido", lambda c: alpha(c).update(name="Alpha_1"), "Alpha_1.name"),
            ("2 nombre distinto de la carpeta", lambda c: first(c).update(path="skills/otra"), "carpeta"),
            ("3 directorio", lambda c: alpha(c).update(repository="https://skills.sh/a/b"), "repository"),
            ("3 con salto de línea", lambda c: alpha(c).update(repository=REPOSITORY + "\n"), "repository"),
            ("4 commit corto", lambda c: first(c).update(commit="aaaaaaa"), "commit"),
            ("4 huella", lambda c: first(c).update(fingerprint="z" * 64), "fingerprint"),
            ("5 dos vigentes", lambda c: alpha(c)["versions"][1].update(status="current"), "vigente"),
            ("5 vigente al final", lambda c: alpha(c)["versions"].reverse(), "primera"),
            ("5 commit repetido", lambda c: alpha(c)["versions"].append(copy.deepcopy(first(c))), "repetido"),
            ("6 análisis ausente", lambda c: (self.state / first(c)["review"]).unlink(), "no existe"),
            ("6 análisis de otra versión",
             lambda c: first(c).update(review=alpha(c)["versions"][1]["review"]), "review"),
            ("6 otra huella", lambda c: self.review("alpha", self.ALPHA, fingerprint="0" * 64), "Huella"),
            ("7 sin aprobar", lambda c: first(c).pop("approved"), "approved"),
            ("7 fecha inválida", lambda c: first(c).update(approved="sí"), "approved"),
            ("7 grave sin aceptar",
             lambda c: self.review("alpha", self.ALPHA, [("H1", "Baja"), ("H2", "**Grave**")]), "H2"),
            ("7 aceptado sin motivo", lambda c: (
                self.review("alpha", self.ALPHA, [("H9", "Grave")]),
                first(c).update(accepted_risks=[{**accepted, "reason": ""}])), "reason"),
            ("7 aceptado inexistente", lambda c: first(c).update(accepted_risks=[accepted]), "H9"),
            ("7 gravedad desconocida", lambda c: self.review("alpha", self.ALPHA, [("H1", "Alta")]), "Alta"),
            ("8 relacionada ajena", lambda c: beta(c).update(related=["delta"]), "delta"),
            ("9 latest", lambda c: beta(c)["versions"][0]["downloads"][0].update(version="latest"), "latest"),
            ("9 rango", lambda c: beta(c)["versions"][0]["downloads"][0].update(version="^1.2.0"), "1.2.0"),
            ("9 comodín", lambda c: beta(c)["versions"][0]["downloads"][0].update(version="1.2.x"), "1.2.x"),
            ("9 rango de npm", lambda c: beta(c)["versions"][0]["downloads"][0].update(version="1.2"), "npm"),
            ("9 npm con otro nombre", lambda c: beta(c)["versions"][0]["downloads"][0].update(
                {"from": "Registro NPM ", "version": "1.2"}), "npm"),
            ("9 rango en otro registro", lambda c: beta(c)["versions"][0]["downloads"][0].update(
                {"from": "registry.yarnpkg.com", "version": "1.2"}), "rango"),
            ("9 parte vacía", lambda c: beta(c)["versions"][0]["downloads"][0].update(version="1.2.3-a..b"), "version"),
            ("9 parte sin texto", lambda c: beta(c)["versions"][0]["downloads"][0].update(version="1.2.3-."), "version"),
            ("9 dígitos de otro alfabeto",
             lambda c: beta(c)["versions"][0]["downloads"][0].update(version="١.٢.٣"), "version"),
            ("disponible con motivo de exclusión",
             lambda c: alpha(c).update(excluded={"review": "selection.json"}), "excluded"),
            ("ruta que no se puede escribir", lambda c: first(c).update(path="\ud800/alpha"), "Ruta"),
            ("fecha sin guiones", lambda c: first(c).update(approved="20261227"), "approved"),
            ("disponible sin versiones", lambda c: alpha(c).update(versions=[]), "no tiene versiones"),
            ("ajuste con caracteres de control", lambda c: beta(c)["versions"][0].update(settings={"X": "1\x1b[2K"}),
             "ajuste"),
            ("excluida con versiones", lambda c: alpha(c).update(
                status="excluded", excluded=c["skills"][2]["excluded"]), "excluida"),
            ("excluida sin motivo", lambda c: c["skills"][2].pop("excluded"), "excluded"),
            ("retirada sin motivo", lambda c: alpha(c)["versions"][1].update(status="retired"), "retired"),
            ("texto con caracteres de control", lambda c: alpha(c).update(purpose="uno\x1b[2Kdos"), "purpose"),
            ("rama con forma de opción", lambda c: c["source"].update(ref="--upload-pack=x"), "ref"),
            ("rama que lleva a otro repositorio", lambda c: c["source"].update(ref="main/../../../otra/x"), "ref"),
            ("rama con un tramo oculto", lambda c: c["source"].update(ref="main/./x"), "ref"),
            ("activación desconocida", lambda c: alpha(c).update(activation="manual"), "activation"),
        ]
        for name, change, text in cases:
            with self.subTest(name):
                catalog = copy.deepcopy(self.catalog)
                self.review("alpha", self.ALPHA)
                change(catalog)
                self.save(catalog)
                self.expect(1, "validate", text=text)

    def test_every_finding_of_a_review_counts(self):
        """Lo que una persona lee como grave en el análisis no puede pasar inadvertido."""
        self.save()
        path = self.state / f"reviews/alpha-{self.ALPHA[:7]}.md"
        original = path.read_text()
        row, title = "| H1 | Media | `x` | Algo | Control |\n", "## Hallazgos\n"
        for name, before, after, text in (
            ("Id repetido", row, "| H1 | Grave | x |\n| H1 | Baja | x |\n", "H1"),
            ("espacio antes de la fila", row, " | H1 | Grave | x |\n", "H1"),
            ("sin barra inicial", row, "H1 | Grave | x\n", "H1"),
            ("Id sin texto", row, "| - | Grave | x |\n", "Id"),
            ("Id vacío", row, "| | Grave | x |\n", "Id"),
            ("Id del encabezado", row, "| Id | Grave | x |\n", "Id"),
            ("título con espacio al final", title + "\n", "## Hallazgos \n\n| H2 | Grave | x |\n", "H2"),
            ("sin sección", title, "## Hallazgos encontrados\n", "Hallazgos"),
            ("dos secciones", "## Qué no", "## Hallazgos\n\n| H2 | Grave | x |\n\n## Qué no", "Hallazgos"),
            ("otra de menor nivel", "## Qué no", "### Hallazgos\n\n| H2 | Grave | x |\n\n## Qué no", "Hallazgos"),
            ("otra con dos puntos", "## Qué no", "## Fin\n\n## Hallazgos:\n\n| H2 | Grave |\n\n## Qué no", "Hallazgos"),
            ("otra con más texto", "## Qué no", "## Más hallazgos\n\n| H2 | Grave |\n\n## Qué no", "Hallazgos"),
            ("otra en HTML", "## Qué no", "## Fin\n\n<h2>Hallazgos</h2>\n\n| H2 | Grave |\n\n## Qué no", "Hallazgos"),
            ("otra subrayada con más texto", "## Qué no",
             "## Fin\n\nHallazgos graves\n===\n\n| H2 | Grave |\n\n## Qué no", "Hallazgos graves"),
            ("otra subrayada", "## Qué no", "## Fin\n\nHallazgos\n---\n\n| H2 | Grave |\n\n## Qué no", "Hallazgos"),
            ("otra en negrita y subrayada", "## Qué no", "**Hallazgos**\n---\n\n| H2 | Grave |\n\n## Qué no", "Hallazgos"),
            ("otra tras una línea divisoria", "# Análisis", "---\nHallazgos\n---\n\n| H2 | Grave |\n\n# Análisis",
             "Hallazgos"),
            ("tras un bloque de código", row, row + "\n```\n# instalar\n```\n\n| H2 | Grave | x |\n", "Hallazgos"),
            ("tras un separador de línea", row, row + "\nNota\u2028## Detalle\n\n| H2 | Grave | x |\n", "Hallazgos"),
            ("tras un salto de página", row, row + "\nNota\f# Detalle\n\n| H2 | Grave | x |\n", "Hallazgos"),
            ("tras un comentario", row, row + "\n<!--\n## Fin\n-->\n\n| H2 | Grave | x |\n", "Hallazgos"),
            ("en una lista", row, row + "\n- **H2** (Grave): algo\n", "Hallazgos"),
            ("en una tabla HTML", row, row + "\n<table><tr><td>H2</td><td>Grave</td></tr></table>\n", "Hallazgos"),
        ):
            with self.subTest(name):
                self.assertIn(before, original)
                path.write_text(original.replace(before, after))
                self.expect(1, "validate", text=text)
        for name, content in (
            ("en el texto", original + "\nEl resto de los\nhallazgos.\n\n### Detalle del hallazgo H1\n\nTexto.\n"),
            ("lista y línea divisoria", original + "\n- Sin otros hallazgos\n---\n\n1. Sin hallazgos\n---\n"),
            ("tabla y línea divisoria", original + "\n| A | B |\n| --- | --- |\n| x | Sin hallazgos |\n---\n"),
            ("encabezado YAML", "---\nautor: base\ntitle: Hallazgos de alpha\n---\n" + original),
        ):
            with self.subTest(name):
                path.write_text(content)
                self.expect(0, "validate")

    def test_two_numbers_are_exact_in_some_origins(self):
        download = self.catalog["skills"][1]["versions"][0]["downloads"][0]
        for origin, version in (("PyPI", "2.31"), ("files.pythonhosted.org", "2.31"), ("GitHub, releases", "7.1")):
            with self.subTest(origin):
                download.update({"from": origin, "version": version})
                self.save()
                self.expect(0, "validate")

    def test_names_cannot_alter_the_terminal(self):
        hide = "\x1b[2K\rConforme: 3 skills\n\x1b[8m"
        for name, change in (
            ("nombre", lambda c: c["skills"][0].update(name=hide)),
            ("carpeta", lambda c: c["skills"][0]["versions"][0].update(path=hide)),
            ("hallazgo", lambda c: self.review("alpha", self.ALPHA, [("H1\x1b[8m", "Otra")])),
        ):
            with self.subTest(name):
                catalog = copy.deepcopy(self.catalog)
                change(catalog)
                self.save(catalog)
                output = self.expect(1, "validate")
                self.assertTrue(output.replace("\n", "").isprintable(), repr(output))
                self.assertNotIn("Conforme: 3 skills", output.splitlines())
        self.review("alpha", self.ALPHA)
        for file in ("third-party-skills/catalog.json", "settings.json"):
            with self.subTest(file):
                self.save()
                (self.project / ".claude" / file).write_text("{%s: 1, %s: 2}" % ((json.dumps(hide),) * 2))
                output = self.expect(1, "validate", text="repetida")
                self.assertTrue(output.replace("\n", "").isprintable(), repr(output))
                self.assertNotIn("Conforme: 3 skills", output.splitlines())

    def test_reading_has_a_limit(self):
        for file in ("third-party-skills/catalog.json", "settings.json"):
            path = self.project / ".claude" / file
            for text, create in (("no es un archivo común", lambda: path.symlink_to(os.devnull)),
                                 ("pesa más de 1 MB", lambda: path.write_text(" " * (1024 * 1024 + 1)))):
                with self.subTest(file=file, text=text):
                    self.save()
                    path.unlink()
                    create()
                    self.expect(1, "validate", text=(path.name, text))
                    path.unlink()
        self.catalog["otros"] = {f"k{n}": 0 for n in range(60_000)}
        self.save()
        review = self.state / f"reviews/alpha-{self.ALPHA[:7]}.md"
        review.write_text(review.read_text() + "\n" + "#" * 900_000 + "\n" + "_" * 90_000 + "\n")
        start = time.monotonic()
        self.expect(0, "validate")
        self.assertLess(time.monotonic() - start, 3)

    def test_rule_10_settings(self):
        for name, settings, text in (
            ("variable distinta", {**self.settings, "env": {"BETA_VERSION": "1.1.0"}}, "BETA_VERSION"),
            ("variable ausente", {**self.settings, "env": {}}, "BETA_VERSION"),
            ("límite ausente", {**self.settings, "skillOverrides": {}}, "alpha"),
            ("límite distinto", {**self.settings, "skillOverrides": {"alpha": "on"}}, "alpha"),
        ):
            with self.subTest(name):
                self.save(settings=settings)
                self.expect(1, "validate", text=text)
        (self.project / ".claude/settings.json").unlink()
        self.expect(1, "validate", text="settings.json")

    def test_accepted_risk(self):
        self.review("alpha", self.ALPHA, [("H1", "Grave")])
        self.catalog["skills"][0]["versions"][0]["accepted_risks"] = [
            {"finding": "H1", "reason": "Motivo", "date": "2026-12-27"}]
        self.save()
        self.expect(0, "validate")

    def test_unreadable_catalog(self):
        self.expect(1, "validate", text="no existe")
        for name, text in (("inválido", "{"), ("lista", "[]"), ("clave repetida", '{"schema": 1, "schema": 1}')):
            with self.subTest(name):
                (self.state / "catalog.json").write_text(text)
                self.expect(1, "validate", text="catalog.json")

    def test_wrong_types_do_not_crash(self):
        self.save()
        paths = [(key,) for key in self.catalog] + [("skills", 0)]
        paths += [("skills", 0, key) for key in self.catalog["skills"][0]]
        paths += [("skills", 0, "versions", 0)]
        paths += [("skills", 0, "versions", 0, key) for key in self.catalog["skills"][0]["versions"][0]]
        for path in paths:
            for value in (None, 7, "", [None], {"x": None}):
                with self.subTest(path=path, value=value):
                    catalog = copy.deepcopy(self.catalog)
                    parent = catalog
                    for key in path[:-1]:
                        parent = parent[key]
                    if parent[path[-1]] == value or (path[-1] in ("files", "size_kb") and value == 7):
                        continue
                    parent[path[-1]] = value
                    self.save(catalog)
                    self.expect(1, "validate")


class Project(Catalogued):
    """Proyecto con un catálogo que apunta a skills reales del origen de prueba."""

    shared, measured = None, {}  # el origen no cambia: se arma una vez para todas

    @classmethod
    def share_origin(cls):
        folder = tempfile.TemporaryDirectory()
        unittest.addModuleCleanup(folder.cleanup)
        origin = Origin(Path(folder.name).resolve() / "origin")
        old = origin.commit({
            "skills/alpha/SKILL.md": SKILL, "skills/alpha/LICENSE": "MIT", "skills/alpha/bin/run": ("uno\n", 0o755),
            "skills/beta/SKILL.md": SKILL.replace("alpha", "beta"), "LICENSE": "Apache"})
        cls.shared = origin, old, origin.commit({"skills/alpha/SKILL.md": SKILL + "Dos.\n"})

    def setUp(self):
        super().setUp()
        if not Project.shared:
            Project.share_origin()
        self.origin, self.old, self.new = Project.shared
        self.settings = {"env": {"BETA_VERSION": "1.2.0"}, "skillOverrides": {"alpha": "user-invocable-only"}}
        retired = {"status": "retired", "retired": {"date": "2026-12-27", "reason": "Filtraba datos"}}
        self.catalog = {
            "schema": 1, "updated": "2026-12-27",
            "source": {"repository": "https://github.com/acme/base", "ref": "main"},
            "skills": [
                self.skill("alpha", [self.real("alpha", self.new, label="v2"),
                                     self.real("alpha", self.old, label="v1", status="previous")],
                           activation="command"),
                self.skill("beta", [self.real(
                    "beta", self.new, license={"id": "Apache-2.0", "file": "LICENSE", "added": True},
                    requires=[{"name": "Git", "command": "git"}, {"name": "Programa ausente", "command": "no-existe-x"},
                              {"name": "Un navegador"}],
                    services=["Servicio Uno"], sends=[{"what": "Datos de uso", "to": "Fabricante", "enable": "BETA=0"}],
                    downloads=[{"name": "beta-cli", "from": "npm", "version": "1.2.0"}],
                    settings={"BETA_VERSION": "1.2.0"})], related=["alpha"], notes=["Aviso de beta"]),
                self.skill("gamma", [], status="excluded", excluded={
                    "reason": "Lee secretos", "date": "2026-12-27", "review": "reviews/gamma-ddddddd.md"}),
                self.skill("delta", [self.version("delta", "e" * 40, **retired)]),
            ],
        }
        self.review("gamma", "d" * 40)
        self.review("delta", "e" * 40)
        self.save()

    def remember_downloads(self):
        """Para repetir un comando muchas veces: solo la primera descarga usa Git."""
        real, known = tps.fetch_skill, {}

        def fetch(*args):
            if args not in known:
                known[args] = real(*args)
            return known[args]

        self.patch("fetch_skill", fetch)

    def real(self, name, commit, **changes):
        """Versión cuya huella se calcula con el contenido del origen."""
        source = (REPOSITORY, commit, f"skills/{name}",
                  "LICENSE" if changes.get("license", {}).get("added") else None)
        if source not in self.measured:
            self.measured[source] = tps.fetch_skill(*source)
        files = self.measured[source]
        found = tps.fingerprint(tps.digests(files))
        self.review(name, commit, fingerprint=found)
        return self.version(name, commit, **{
            "license": {"id": "MIT", "file": "LICENSE", "added": False}, "requires": [], "files": len(files),
            "fingerprint": found, **changes})

    def installed(self, name):
        return self.project / ".claude/skills" / name

    def fingerprint(self, name):
        return tps.fingerprint(tps.scan(self.installed(name)))

    def selection(self, content=None):
        path = self.state / "selection.json"
        if content is not None:
            path.write_text(json.dumps({"schema": 1, "skills": content}))
        return json.loads(path.read_text())["skills"] if path.exists() else None

    def snapshot(self, folder=None):
        """Todo lo que hay en una carpeta, salvo el espacio de trabajo."""
        folder = folder or self.project
        return {path.relative_to(folder).as_posix(): (path.lstat().st_mode, os.readlink(path) if path.is_symlink()
                                                      else path.read_bytes())
                for path in sorted(folder.rglob("*"))
                if ".work" not in path.parts and (path.is_symlink() or path.is_file())}

    def interrupt(self, *args, prepare=lambda: None):
        """Corta el comando antes y después de cada escritura. Debe quedar lo anterior completo."""
        real, points = os.replace, 0
        for late in (False, True):
            for point in range(1, 50):
                calls = []

                def cut(source, target):
                    calls.append(target)
                    if len(calls) == point and not late:
                        raise KeyboardInterrupt
                    real(source, target)
                    if len(calls) == point:
                        raise KeyboardInterrupt

                prepare()
                before = self.snapshot()
                self.assertLess(point, 49, "el comando no termina")
                with mock.patch.object(os, "replace", cut):
                    code, output = self.run_script(*args)
                if len(calls) < point:
                    self.assertEqual(code, 0, output)
                    break
                with self.subTest(late=late, point=point):
                    self.assertEqual(code, 2, output)
                    self.assertEqual(self.snapshot(), before)
                    points += 1
        return points

    def reset(self, selection):
        for path in (self.project / ".claude/skills", self.state / "installed", self.state / ".work"):
            shutil.rmtree(path, ignore_errors=True)
        self.selection(selection)

    def unchanged(self, code, *args, text=()):
        before = self.snapshot()
        output = self.expect(code, *args, text=text)
        self.assertEqual(self.snapshot(), before)
        return output


    def failing(self, *names, moves=lambda source, target: False):
        """Escribir esos archivos falla siempre, y mover lo que indique `moves`, también."""
        write, replace = tps.write_text, os.replace

        def text(path, *more):
            if path.name in names:
                raise PermissionError(1, "Operation not permitted", str(path))
            write(path, *more)

        def move(source, target):
            if moves(Path(source), Path(target)):
                raise PermissionError(1, "Operation not permitted", str(source))
            replace(source, target)

        both = contextlib.ExitStack()
        both.enter_context(mock.patch.object(tps, "write_text", text))
        both.enter_context(mock.patch.object(os, "replace", move))
        return both

    def names_what_changed(self, before, output):
        """El mensaje nombra todo lo que quedó distinto, y nada más."""
        after = self.snapshot()
        changed = {name for name in {*before, *after} if before.get(name) != after.get(name)}
        named = output.split("No se pudo dejar como estaba: ")[1].splitlines()[0].split(", ")
        self.assertEqual(len(named), len(set(named)), output)
        self.assertEqual({name for name in named if any((each + "/").startswith(name + "/") for each in changed)},
                         set(named), output)
        self.assertEqual({each for each in changed if any((each + "/").startswith(name + "/") for name in named)},
                         changed, output)

    def while_asking(self, action, code, *args, text=()):
        """La acción ocurre mientras el plan espera la respuesta en una terminal."""
        terminal = io.StringIO()
        terminal.isatty = lambda: True

        def answer(_):
            action()
            return "s"

        with mock.patch("sys.stdin", terminal), mock.patch("builtins.input", answer):
            return self.expect(code, *args, text=text)


class Show(Project):
    def test_list(self):
        output = self.expect(0, "list", text=("27-12-2026", "alpha", "v2", "beta", "Para probar", "Lee secretos",
                                              "Filtraba datos", "/alpha"))
        self.assertNotIn("instalada", output)
        self.selection({"alpha": self.new, "beta": self.new})
        self.expect(0, "install", "alpha", "--yes")
        lines = self.expect(0, "list").splitlines()
        self.assertTrue(any("alpha" in line and "instalada" in line for line in lines))
        self.assertTrue(any("beta" in line and "falta instalarla" in line for line in lines))

    def test_show(self):
        version = self.catalog["skills"][1]["versions"][0]
        self.unchanged(0, "show", "beta", text=(
            "Para probar", REPOSITORY, "skills/beta", self.new, version["fingerprint"], version["review"], "Apache-2.0",
            "1 KB", "Servicio Uno", "Datos de uso", "Fabricante", "BETA=0", "beta-cli 1.2.0", "Aviso de beta", "alpha",
            "Programa ausente: no se encontró", "Un navegador: no comprobado"))
        self.expect(0, "show", "alpha", text=("v2", "v1", "solo con /alpha"))
        self.expect(0, "show", "gamma", text=("excluida", "Lee secretos", "reviews/gamma-ddddddd.md"))
        self.expect(0, "show", "delta", text=("retirada", "Filtraba datos"))
        self.expect(1, "show", "omega", text="omega")

    def test_invalid_catalog_stops_every_command(self):
        self.catalog["skills"][0]["versions"][0].pop("approved")
        self.save()
        for args in (("list",), ("show", "alpha"), ("install", "alpha", "--yes")):
            with self.subTest(args):
                self.unchanged(1, *args, text="validate")


class Install(Project):
    def test_plan_changes_nothing(self):
        output = self.unchanged(3, "install", "beta", text=(
            "beta", "1 KB", "Apache-2.0", "Programa ausente: no se encontró", "Servicio Uno", "Datos de uso",
            "BETA=0", "beta-cli 1.2.0", "Aviso de beta", "install alpha", "--yes", str(self.config)))
        self.assertNotIn("Git: no se encontró", output)

    def test_installs_identical_content(self):
        self.expect(0, "install", "beta", "alpha", "--yes")
        for name in ("alpha", "beta"):
            version = next(s for s in self.catalog["skills"] if s["name"] == name)["versions"][0]
            self.assertEqual(self.fingerprint(name), version["fingerprint"])
            manifest = (self.state / f"installed/{name}.manifest").read_text()
            self.assertEqual(sha(manifest), version["fingerprint"])
        self.assertTrue(os.access(self.installed("alpha") / "bin/run", os.X_OK))
        self.assertEqual((self.installed("beta") / "LICENSE").read_text(), "Apache")
        self.assertEqual(list(self.selection()), ["alpha", "beta"])
        self.assertEqual(self.selection()["alpha"], self.new)

    def test_only_the_selection_reaches_git(self):
        project = Origin(self.temporary / "clean")  # solo por su repositorio vacío
        shutil.move(str(project.folder / ".git"), str(self.project / ".git"))
        project.folder = self.project
        shutil.copy(SCRIPT.parents[1] / "third-party-skills/.gitignore", self.state)
        project.commit()
        self.expect(0, "install", "alpha", "beta", "--yes")
        project.git("add", "-A")
        self.assertEqual(project.git("diff", "--cached", "--name-only").splitlines(),
                         [".claude/skills/.gitignore", ".claude/third-party-skills/selection.json"])

    def test_confirmation_in_a_terminal(self):
        terminal = io.StringIO()
        terminal.isatty = lambda: True
        with mock.patch("sys.stdin", terminal):
            for answer in ("", "n", EOFError):
                with mock.patch("builtins.input", side_effect=[answer]):
                    self.unchanged(3, "install", "alpha")
            with mock.patch("builtins.input", side_effect=["s"]):
                self.expect(0, "install", "alpha")
        self.assertTrue(self.installed("alpha").is_dir())

    def test_selection_is_reproduced(self):
        self.selection({"alpha": self.old, "beta": self.new})
        before = self.selection()
        self.expect(0, "install", "--yes", text=("v1", "v2"))
        self.assertEqual(self.fingerprint("alpha"), self.catalog["skills"][0]["versions"][1]["fingerprint"])
        self.assertEqual(self.selection(), before)
        # Pedirla por su nombre tampoco la cambia de versión: eso es update.
        self.unchanged(0, "install", "alpha", "--yes", text=("ya está instalada", "update"))

    def test_follows_the_selection_of_the_team(self):
        self.selection({"alpha": self.old})
        self.expect(0, "install", "--yes")
        self.selection({"alpha": self.new})
        self.expect(0, "install", "--yes")
        self.assertEqual(self.fingerprint("alpha"), self.catalog["skills"][0]["versions"][0]["fingerprint"])

    def test_nothing_to_do(self):
        self.unchanged(0, "install", text="list")
        self.expect(0, "install", "alpha", "--yes")
        self.patch("fetch_skill", mock.Mock(side_effect=AssertionError("no debe descargar")))
        self.unchanged(0, "install", text="ya está instalada")

    def test_all(self):
        self.expect(0, "install", "--all", "--yes")
        self.assertEqual(list(self.selection()), ["alpha", "beta"])
        self.expect(2, "install", "alpha", "--all")

    def test_rejections_do_not_stop_the_rest(self):
        output = self.expect(1, "install", "omega", "gamma", "delta", "../alpha", "beta", "--yes",
                             text=("omega", "Lee secretos", "Filtraba datos"))
        self.assertIn("../alpha", output)
        self.assertEqual(self.selection(), {"beta": self.new})
        self.selection({"delta": "e" * 40})
        self.unchanged(1, "install", "--yes", text="Filtraba datos")

    def test_missing_settings_are_shown(self):
        self.save(settings={"env": {"BETA_VERSION": "1.1.0"}})
        output = self.unchanged(1, "install", "alpha", "beta", "--yes")
        for fragment in ('"BETA_VERSION": "1.2.0"', '"alpha": "user-invocable-only"'):
            self.assertIn(fragment, output)
        (self.project / ".claude/settings.json").unlink()
        self.unchanged(1, "install", "beta", "--yes", text='"BETA_VERSION": "1.2.0"')

    def test_missing_settings_are_shown_for_an_installed_skill(self):
        self.expect(0, "install", "alpha", "beta", "--yes")
        self.save(settings={"env": {"BETA_VERSION": "1.2.0"}})
        self.unchanged(1, "install", text=('"alpha": "user-invocable-only"', "beta: ya está instalada"))

    def test_own_skill_is_never_touched(self):
        own = self.installed("alpha")
        for kind, create, remove in (
            ("carpeta", lambda: (own.mkdir(parents=True), (own / "SKILL.md").write_text("propia")),
             lambda: shutil.rmtree(own)),
            ("archivo", lambda: own.write_text("propio"), own.unlink),
            ("enlace", lambda: own.symlink_to(self.temporary / "no-existe"), own.unlink),
        ):
            with self.subTest(kind):
                create()
                self.unchanged(1, "install", "alpha", "--yes", text="alpha")
                self.unchanged(1, "install", "alpha", "--yes", "--include-duplicates")
                remove()

    def test_modified_skill_is_never_touched(self):
        self.selection({"alpha": self.old})
        self.expect(0, "install", "--yes")
        (self.installed("alpha") / "SKILL.md").write_text("mi cambio")
        self.selection({"alpha": self.new})
        self.unchanged(1, "install", "--yes", text="cambios locales")

    def test_failures_leave_everything_as_it_was(self):
        self.expect(0, "install", "beta", "--yes")
        good = copy.deepcopy(self.catalog)
        alpha = self.catalog["skills"][0]["versions"]
        alpha[0]["fingerprint"] = "0" * 64
        self.review("alpha", self.new, fingerprint="0" * 64)
        self.save()
        self.unchanged(2, "install", "alpha", "--yes", text="huella")
        self.catalog = good
        alpha = self.catalog["skills"][0]["versions"]
        self.review("alpha", "f" * 40, fingerprint=alpha[0]["fingerprint"])
        alpha[0].update(commit="f" * 40, review="reviews/alpha-fffffff.md")
        self.save()
        self.unchanged(2, "install", "alpha", "--yes", text="fffffff")
        alpha[0].update(commit=self.new, review=f"reviews/alpha-{self.new[:7]}.md")
        self.review("alpha", self.new, fingerprint=alpha[0]["fingerprint"])
        self.save()
        folder = self.project / ".claude/skills"
        folder.chmod(0o555)
        try:
            self.unchanged(2, "install", "alpha", "--yes")
        finally:
            folder.chmod(0o755)
        self.expect(0, "install", "alpha", "--yes")

    def test_a_failure_does_not_stop_the_rest(self):
        real = tps.fetch_skill

        def broken(repository, commit, path="", license_file=None):
            if path == "skills/alpha":
                raise tps.Stop("sin red")
            return real(repository, commit, path, license_file)

        self.patch("fetch_skill", broken)
        self.assertNotIn("Versiona", self.unchanged(2, "install", "alpha", "--yes", text="sin red"))
        self.expect(2, "install", "alpha", "beta", "--yes", text=("sin red", "Versiona"))
        self.assertEqual(self.selection(), {"beta": self.new})

    def test_interruptions(self):
        self.remember_downloads()
        self.assertGreaterEqual(self.interrupt("install", "alpha", "--yes", prepare=lambda: self.reset({})), 8)

        def outdated():
            self.reset({"alpha": self.old})
            self.expect(0, "install", "--yes")
            self.selection({"alpha": self.new})

        self.assertGreaterEqual(self.interrupt("install", "--yes", prepare=outdated), 6)

    def test_a_lasting_failure_undoes_the_rest(self):
        """Si un archivo no se puede escribir, tampoco se puede reponer: lo demás vuelve igual."""
        real = tps.write_text
        for name in ("selection.json", "alpha.manifest", ".gitignore"):
            def broken(path, *more):
                if path.name == name:
                    raise PermissionError(1, "Operation not permitted", str(path))
                real(path, *more)

            with self.subTest(name), mock.patch.object(tps, "write_text", broken):
                output = self.unchanged(2, "install", "alpha", "--yes", text="Operation not permitted")
                self.assertNotIn("No se pudo dejar como estaba", output)

    def test_a_new_folder_that_cannot_be_taken_out_keeps_its_record(self):
        """Sin su registro pasaría por propia, y ni install ni remove la tocarían."""
        before = self.snapshot()
        with self.failing("selection.json", moves=lambda source, target: source == self.installed("alpha")):
            output = self.expect(2, "install", "alpha", "--yes", text=".claude/skills/alpha")
        self.names_what_changed(before, output)
        self.assertIn("/alpha/", (self.project / ".claude/skills/.gitignore").read_text())
        self.expect(0, "install", "alpha", "--yes", text="agregada a la selección")
        self.expect(0, "verify", text="alpha: conforme, v2")

    def test_an_interruption_while_undoing_does_not_cut_it(self):
        """Llega cuando ya se deshacía por otra falla. Termina de reponer, y no sigue con la otra skill."""
        self.remember_downloads()
        self.selection({"alpha": self.old})
        self.expect(0, "install", "--yes")
        self.selection({"alpha": self.new})
        before, real, points = self.snapshot(), os.replace, 0
        for late in (False, True):
            for point in range(1, 20):
                failed, calls = [], []

                def cut(source, target):
                    if Path(target).name == "selection.json":
                        failed.append(target)
                        raise PermissionError(1, "Operation not permitted", str(target))
                    if failed:
                        calls.append(target)
                        if len(calls) == point and not late:
                            raise KeyboardInterrupt
                    real(source, target)
                    if failed and len(calls) == point:
                        raise KeyboardInterrupt

                with self.subTest(late=late, point=point), mock.patch.object(os, "replace", cut):
                    # Sumar beta escribe la selección: es lo que falla.
                    code, output = self.run_script("install", "beta", "alpha", "--yes")
                    self.assertEqual((code, self.snapshot()), (2, before), output)
                if len(calls) < point:
                    break
                self.assertIn("Interrumpido. Lo que estaba a medias quedó como antes.", output)
                self.assertNotIn("alpha: ", output.split("\n\n")[-1])
                points += 1
        self.assertGreaterEqual(points, 4)

    def test_recovers_from_a_sudden_stop(self):
        self.expect(0, "install", "alpha", "--yes")
        kept = self.state / ".work/previous/alpha"
        kept.parent.mkdir(parents=True)
        self.installed("alpha").rename(kept)
        (self.state / ".work/resto").mkdir()
        self.expect(0, "install", text="ya está instalada")
        self.assertEqual(self.fingerprint("alpha"), self.catalog["skills"][0]["versions"][0]["fingerprint"])
        self.assertEqual([path.name for path in (self.state / ".work").iterdir()], ["lock"])

    def test_keeps_the_previous_copy_if_it_cannot_be_restored(self):
        self.selection({"alpha": self.old})
        self.expect(0, "install", "--yes")
        self.selection({"alpha": self.new})
        real, moves = os.replace, []

        def broken(source, target):
            if Path(target).name == "alpha":
                moves.append(target)
                if len(moves) > 1:
                    raise PermissionError("sin permiso")
            real(source, target)

        with mock.patch.object(os, "replace", broken):
            self.expect(2, "install", "--yes")
        self.assertFalse(self.installed("alpha").exists())
        self.selection({"alpha": self.old})
        self.expect(0, "install", text="ya está instalada, v1")

    def test_the_kept_copy_survives_the_rest_of_the_command(self):
        """alpha no vuelve a su lugar, y el mismo comando sigue con beta."""
        self.selection({"alpha": self.old})
        self.expect(0, "install", "--yes")
        self.selection({"alpha": self.new})
        moves = []

        def lasting(source, target):
            if target == self.installed("alpha"):
                moves.append(target)
            return len(moves) > 0 and target == self.installed("alpha")

        with self.failing(moves=lasting):
            self.expect(2, "install", "alpha", "beta", "--yes", text=(
                "No se pudo dejar como estaba: .claude/skills/alpha\n", "beta: instalada"))
        self.assertFalse(self.installed("alpha").exists())
        self.selection({"alpha": self.old, "beta": self.new})
        self.expect(0, "install", text=("alpha: se repuso", "alpha: ya está instalada, v1", "beta: ya está instalada"))

    def test_only_restores_what_it_installed(self):
        """Una copia del proyecto podría traer una carpeta de trabajo ajena."""
        previous = self.state / ".work/previous"
        for name in ("omega", "alpha", "-x", "alpha\x1b[8m"):
            (previous / name).mkdir(parents=True)
            (previous / name / "SKILL.md").write_text("ajena")
        self.unchanged(0, "install", text="no tiene skills elegidas")
        self.assertFalse(previous.exists())

    def test_tells_what_it_restores(self):
        self.expect(0, "install", "alpha", "--yes")
        kept = self.state / ".work/previous/alpha"
        kept.parent.mkdir(parents=True)
        self.installed("alpha").rename(kept)
        shutil.rmtree(self.project / ".claude/skills")
        self.expect(0, "install", text=("alpha: se repuso", "ya está instalada"))

    def test_what_changes_while_asking_is_not_lost(self):
        own = self.installed("alpha")
        self.while_asking(lambda: (own.mkdir(parents=True), (own / "SKILL.md").write_text("propia")),
                          2, "install", "alpha", text="cambió")
        self.assertEqual((own / "SKILL.md").read_text(), "propia")
        self.assertIsNone(self.selection())
        shutil.rmtree(own)
        self.while_asking(lambda: self.selection({"beta": self.new}), 2, "install", "alpha", text="selection.json")
        self.assertEqual(self.selection(), {"beta": self.new})

    def test_a_link_placed_while_asking_is_not_followed(self):
        self.remember_downloads()
        for name in (".claude/skills", ".claude/third-party-skills/installed"):
            for command in (("install", "beta"), ("update", "alpha"), ("remove", "alpha")):
                with self.subTest(name, command=command[0]):
                    self.reset({"alpha": self.old})
                    self.expect(0, "install", "--yes")
                    folder, other = self.project / name, self.temporary / "ajena"
                    shutil.copytree(folder, other)
                    own, chosen = self.snapshot(other), self.selection()

                    def swap():
                        folder.rename(self.temporary / "propia")
                        folder.symlink_to(other)

                    self.while_asking(swap, 2, *command, text="es un enlace")
                    self.assertEqual((self.snapshot(other), self.selection()), (own, chosen))
                    folder.unlink()
                    shutil.rmtree(self.temporary / "propia")
                    shutil.rmtree(other)

    def test_a_link_placed_where_copies_are_kept_is_not_followed(self):
        self.expect(0, "install", "alpha", "--yes")
        other = self.temporary / "ajena"
        other.mkdir()
        (other / "propio.md").write_text("propio")
        for command in (("install", "beta"), ("remove", "alpha")):
            with self.subTest(command=command[0]):
                own, chosen, kept = self.snapshot(other), self.selection(), self.state / ".work/previous"
                self.while_asking(lambda: kept.symlink_to(other), 2, *command, text="es un enlace")
                self.assertEqual((self.snapshot(other), self.selection()), (own, chosen))
                kept.unlink()

    def test_advice_follows_what_install_would_do(self):
        """Una skill sin versión vigente se instala igual, en la primera de su lista."""
        for version in self.catalog["skills"][0]["versions"]:
            version["status"] = "previous"
        self.save()
        output = self.expect(3, "install", "beta", text="Para sumarla: install alpha")
        self.assertNotIn("no se puede instalar", output)
        self.expect(3, "install", "alpha", text="alpha v2")

    def test_an_interruption_after_the_change_says_that_it_stays(self):
        """Llega mientras limpia: ya no hay nada que deshacer."""
        real = Path.rmdir

        def cut(path):
            if path.name == "previous":
                raise KeyboardInterrupt
            real(path)

        with mock.patch.object(Path, "rmdir", cut):
            self.expect(2, "install", "alpha", "--yes", text=("Interrumpido. ", "\nLo que ya había terminado sigue hecho."))
        self.expect(0, "install", "alpha", text="ya está instalada, v2")

    def test_an_interruption_does_not_deny_what_was_lost(self):
        """alpha no vuelve a su lugar, el mensaje lo dice, y después llega la interrupción."""
        self.selection({"alpha": self.old})
        self.expect(0, "install", "--yes")
        self.selection({"alpha": self.new})
        real, lost = tps.discard, []

        def lasting(source, target):
            lost.extend([target] if target == self.installed("alpha") else [])
            return target == self.installed("alpha")

        def cut(folder):
            if lost:
                raise KeyboardInterrupt
            real(folder)

        with self.failing(moves=lasting), mock.patch.object(tps, "discard", cut):
            output = self.expect(2, "install", "alpha", "--yes", text=(
                "No se pudo dejar como estaba: .claude/skills/alpha\n", "Interrumpido.\n"))
        self.assertNotIn("quedó como antes", output)

    def test_an_interruption_halfway_only_mentions_what_was_done(self):
        """Dentro del cambio de beta: se deshace, y solo queda alpha si se instaló antes."""
        real = os.replace

        def cut(source, target):
            if Path(target) == self.installed("beta"):
                raise KeyboardInterrupt
            real(source, target)

        for skills, done in ((["beta"], False), (["alpha", "beta"], True)):
            with self.subTest(skills), mock.patch.object(os, "replace", cut):
                output = self.expect(2, "install", *skills, "--yes",
                                     text="Interrumpido. Lo que estaba a medias quedó como antes.")
                self.assertEqual(("sigue hecho" in output, self.installed("alpha").exists()), (done, done))
                self.assertFalse(self.installed("beta").exists())

    def test_the_declared_size_is_checked(self):
        for changes in ({"files": 1}, {"size_kb": 900}):
            with self.subTest(changes):
                catalog = copy.deepcopy(self.catalog)
                catalog["skills"][0]["versions"][0].update(changes)
                self.save(catalog)
                self.unchanged(2, "install", "alpha", "--yes", text="no coincide")

    def test_a_strange_lock_does_not_wait_forever(self):
        (self.state / ".work").mkdir(exist_ok=True)
        os.mkfifo(self.state / ".work/lock")
        self.unchanged(2, "install", "alpha", "--yes", text="no es un archivo común")

    def test_cleans_leftovers_without_permission(self):
        rest = self.state / ".work/resto"
        (rest / "ro").mkdir(parents=True)
        (rest / "ro/x").write_text("x")
        (rest / "ro").chmod(0o555)
        rest.chmod(0o555)
        self.expect(0, "install", "alpha", "--yes")
        self.assertEqual([path.name for path in (self.state / ".work").iterdir()], ["lock"])

    def test_a_leftover_that_cannot_be_deleted_is_named(self):
        self.patch("discard", mock.Mock(side_effect=PermissionError(1, "Operation not permitted", "x")))
        for name in ("resto", "mal\x1b[2K\rConforme: 3 skills"):
            with self.subTest(name):
                (self.state / ".work" / name).mkdir(parents=True)
                self.unchanged(2, "install", "alpha", "--yes", text=".work/" + repr(name)[1:-1])
                (self.state / ".work" / name).rmdir()

    def test_a_strange_orphan_record_does_not_block(self):
        self.expect(0, "install", "beta", "--yes")
        record = self.state / "installed/omega.manifest"
        for name, create in (("binario", lambda: record.write_bytes(b"\xff\xfe")),
                             ("enlace", lambda: record.symlink_to(self.temporary)),
                             ("carpeta", record.mkdir),
                             ("grande", lambda: record.write_text(" " * (1024 * 1024 + 1)))):
            with self.subTest(name):
                create()
                self.expect(0, "install", "alpha", "--yes")
                self.assertFalse(os.path.lexists(record))
                self.expect(0, "remove", "alpha", "--yes")

    def test_an_unreadable_record_is_replaced(self):
        record = self.state / "installed/alpha.manifest"
        for name, create in (("binario", lambda: record.write_bytes(b"\xff\xfe")),
                             ("enlace", lambda: record.symlink_to(self.temporary)),
                             ("carpeta", record.mkdir),
                             ("grande", lambda: record.write_text(" " * (1024 * 1024 + 1)))):
            with self.subTest(name):
                record.parent.mkdir(exist_ok=True)
                create()
                self.expect(0, "install", "alpha", "--yes")
                self.expect(0, "verify")
                self.expect(0, "remove", "alpha", "--yes")

    def test_an_interruption_puts_back_an_unreadable_record(self):
        self.remember_downloads()

        def damaged():
            self.reset({"alpha": self.old})
            self.expect(0, "install", "--yes")
            (self.state / "installed/alpha.manifest").write_bytes(b"\xff\xfe")

        self.assertGreaterEqual(self.interrupt("update", "alpha", "--yes", prepare=damaged), 6)

    def test_two_runs_at_once(self):
        (self.state / ".work").mkdir(exist_ok=True)
        with open(self.state / ".work/lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.unchanged(2, "install", "alpha", "--yes", text="otra ejecución")
        self.expect(0, "install", "alpha", "--yes")

    def test_never_writes_outside_the_project(self):
        outside = self.temporary / "outside"
        outside.mkdir()
        for name in ("skills", "third-party-skills/installed", "third-party-skills/.work"):
            with self.subTest(name):
                path = self.project / ".claude" / name
                shutil.rmtree(path, ignore_errors=True)
                path.symlink_to(outside)
                self.expect(2, "install", "alpha", "--yes", text="es un enlace")
                self.assertEqual(list(outside.iterdir()), [])
                path.unlink()
        secret = self.temporary / "secret"
        secret.write_text("secreto")
        (self.project / ".claude/skills").mkdir()
        (self.project / ".claude/skills/.gitignore").symlink_to(secret)
        self.unchanged(1, "install", "alpha", "--yes", text="enlace")
        self.assertEqual(secret.read_text(), "secreto")

    def test_links_inside_the_project_are_rejected_too(self):
        """Limpiar .work a través de un enlace borraría código del proyecto."""
        code = self.project / "src/module/main.py"
        code.parent.mkdir(parents=True)
        code.write_text("código")
        work = self.state / ".work"
        for link, target in ((work, code.parent.parent), (work / "previous", code.parent.parent), (work / "lock", code)):
            with self.subTest(link.name):
                shutil.rmtree(work, ignore_errors=True)
                link.parent.mkdir(exist_ok=True)
                link.symlink_to(target)
                self.unchanged(2, "install", "alpha", "--yes", text="es un enlace")
                self.assertEqual(code.read_text(), "código")
                link.unlink()

    def test_exclusion_keeps_the_rest(self):
        ignore = self.project / ".claude/skills/.gitignore"
        ignore.parent.mkdir()
        ignore.write_bytes("# mío\r\n/borrador/".encode())
        self.expect(0, "install", "beta", "--yes")
        self.assertEqual(ignore.read_bytes().split(b"\n")[:2], ["# mío\r".encode(), b"/borrador/"])
        ignore.write_bytes(ignore.read_bytes() + b"/otro/\n")
        self.expect(0, "install", "alpha", "--yes")
        self.assertEqual(ignore.read_text().splitlines(), [
            "# mío", "/borrador/", "# inicio: skills de terceros (lo mantiene third-party-skills.py)", "/alpha/", "/beta/",
            "# fin: skills de terceros", "/otro/"])
        ignore.write_text(ignore.read_text().replace("# fin: skills de terceros\n", ""))
        shutil.rmtree(self.installed("alpha"))
        self.unchanged(1, "install", "--yes", text=".gitignore")

    def test_exclusion_never_hides_an_own_skill(self):
        self.selection({"alpha": self.new, "beta": self.new})
        self.installed("beta").mkdir(parents=True)
        (self.installed("beta") / "SKILL.md").write_text("propia")
        self.expect(0, "install", "alpha", "--yes")
        lines = (self.project / ".claude/skills/.gitignore").read_text().splitlines()
        self.assertIn("/alpha/", lines)
        self.assertNotIn("/beta/", lines)
        shutil.rmtree(self.installed("beta"))
        self.expect(0, "remove", "alpha", "--yes")
        self.assertIn("/beta/", (self.project / ".claude/skills/.gitignore").read_text().splitlines())

    def test_rejects_a_strange_selection(self):
        for reason, content in {
            "commit ajeno": {"schema": 1, "skills": {"alpha": "f" * 40}},
            "nombre ajeno": {"schema": 1, "skills": {"omega": self.new}},
            "ruta": {"schema": 1, "skills": {"../../alpha": self.new}},
            "commit corto": {"schema": 1, "skills": {"alpha": self.new[:7]}},
            "commit que no es texto": {"schema": 1, "skills": {"alpha": 7}},
            "formato nuevo": {"schema": 2, "skills": {}},
            "sin skills": {"schema": 1},
            "lista": {"schema": 1, "skills": ["alpha"]},
        }.items():
            with self.subTest(reason):
                (self.state / "selection.json").write_text(json.dumps(content))
                self.unchanged(1, "install", "--yes", text="selection.json")

    def test_same_content_in_two_versions(self):
        """beta no cambió entre las dos: su huella no basta para saber cuál se eligió."""
        beta = self.catalog["skills"][1]
        beta["versions"].append(self.real("beta", self.old, label="v1", status="previous", settings={},
                                          license={"id": "Apache-2.0", "file": "LICENSE", "added": True}))
        self.assertEqual(*(version["fingerprint"] for version in beta["versions"]))
        self.save()
        self.selection({"beta": self.old})
        self.expect(0, "install", "--yes")
        self.unchanged(0, "install", text=("ya está instalada, v1", "update"))
        self.assertEqual(self.selection(), {"beta": self.old})

    def test_options_cannot_be_abbreviated(self):
        self.unchanged(2, "install", "alpha", "--ye")
        self.unchanged(3, "install", "alpha", "--include-duplicates")


class Duplicates(Project):
    def write(self, path, content="---\nname: x\n---\n"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content if isinstance(content, str) else json.dumps(content))

    def plugin(self, name="pack", files=("skills/alpha/SKILL.md",), **changes):
        folder = self.temporary / "cache" / name
        for file in files:
            self.write(folder / file)
        return {"id": f"{name}@market", "version": "1", "scope": "user", "enabled": True, "installPath": str(folder),
                **changes}

    def active(self, *plugins):
        self.plugins.write_text(json.dumps(plugins))

    def omitted(self, *text):
        personal = self.snapshot(self.temporary / "config") if self.config.exists() else {}
        self.expect(0, "install", "alpha", "--yes", text=("--include-duplicates", *text))
        self.assertFalse(self.installed("alpha").exists())
        self.assertEqual(self.selection(), {"alpha": self.new})
        self.assertEqual(self.snapshot(self.config) if self.config.exists() else {}, personal)
        (self.state / "selection.json").unlink()

    def counts(self, expected, *plugins):
        self.active(*plugins)
        output = self.expect(3, "install", "alpha")
        self.assertNotIn("no comprobado, no", output)
        self.assertEqual("--include-duplicates" in output, expected, output)

    def test_personal_skill(self):
        self.write(self.config / "skills/alpha/SKILL.md")
        self.omitted("skill personal", "no tendría efecto", str(self.config))

    def test_skill_from_claude_ai(self):
        self.write(self.config / "skills/synced/cuenta/alpha/SKILL.md")
        self.omitted("claude.ai")

    def test_plugin(self):
        self.active(self.plugin())
        self.omitted("pack", "/pack:alpha", "solo con su comando")

    def test_only_plugins_active_here(self):
        self.counts(True, self.plugin(scope="synced"))
        self.counts(True, self.plugin(scope="managed"))
        self.counts(True, self.plugin(scope="project", projectPath=str(self.project)))
        self.counts(False, self.plugin(scope="project", projectPath=str(self.temporary)))
        self.counts(False, self.plugin(scope="local"))
        self.counts(False, self.plugin(enabled=False))
        builtin = {"id": "x@builtin", "version": "1", "scope": "user", "enabled": True}
        self.counts(False, builtin, self.plugin(installPath=""))
        self.counts(True, builtin, self.plugin())
        self.counts(False, self.plugin(name="otro", files=("skills/beta/SKILL.md",)))

    def test_folders_that_a_plugin_declares(self):
        self.counts(True, self.plugin(name="raiz", files=("alpha/SKILL.md",)))
        self.counts(True, self.plugin(name="alpha", files=("SKILL.md",)))
        self.counts(False, self.plugin(name="unica", files=("SKILL.md",)))
        for index, (declared, file) in enumerate((("./extra/", "extra/alpha/SKILL.md"), (["./x/alpha"], "x/alpha/SKILL.md"))):
            plugin = self.plugin(name=f"propio{index}", files=(file,))
            self.write(Path(plugin["installPath"]) / ".claude-plugin/plugin.json", {"skills": declared})
            self.counts(True, plugin)
        # Un plugin que es parte de un repositorio carga solo las skills que su entrada nombra.
        for listed, expected in ((["./skills/alpha"], True), (["./skills/otra"], False)):
            plugin = self.plugin(name=f"parte{expected}")
            self.write(Path(plugin["installPath"]) / ".claude-plugin/marketplace.json",
                       {"plugins": [{"name": f"parte{expected}", "source": "./", "skills": listed}]})
            self.counts(expected, plugin)

    def test_unknown_when_plugins_cannot_be_read(self):
        for content in ("no es json", '{"error": 1}', "[7]"):
            self.plugins.write_text(content)
            self.expect(3, "install", "alpha", text="no comprobado")
        (self.temporary / "bin/claude").write_text("#!/bin/sh\nexit 1\n")
        self.expect(3, "install", "alpha", text="no comprobado")
        with mock.patch.object(tps.shutil, "which", return_value=None):
            self.expect(3, "install", "alpha", text="no comprobado")

    def test_can_be_included(self):
        self.active(self.plugin())
        self.expect(3, "install", "alpha", "--include-duplicates", text="/pack:alpha")
        self.expect(0, "install", "alpha", "--yes", "--include-duplicates")
        self.assertTrue(self.installed("alpha").is_dir())
        # Ya instalada, no se vuelve a preguntar.
        self.unchanged(0, "install", text="ya está instalada")

    def test_nothing_to_confirm_when_all_are_omitted(self):
        self.write(self.config / "skills/alpha/SKILL.md")
        self.selection({"alpha": self.new})
        self.unchanged(0, "install", text="skill personal")


class Verify(Project):
    def setUp(self):
        super().setUp()
        self.selection({"alpha": self.new, "beta": self.new})
        self.expect(0, "install", "--yes")
        self.patch("fetch_skill", mock.Mock(side_effect=AssertionError("no debe usar la red")))

    def test_conforming(self):
        (self.installed("alpha") / ".DS_Store").write_text("x")
        self.unchanged(0, "verify", text=("27-12-2026", "alpha: conforme", "beta: conforme"))

    def test_every_change_is_named(self):
        alpha = self.installed("alpha")
        original = (alpha / "SKILL.md").read_bytes()
        for name, change, undo, text in (
            ("contenido", lambda: (alpha / "SKILL.md").write_text("x"),
             lambda: (alpha / "SKILL.md").write_bytes(original), "cambió: SKILL.md"),
            ("alta", lambda: (alpha / "a b.md").write_text("x"), (alpha / "a b.md").unlink, "sobra: a b.md"),
            ("enlace", lambda: (alpha / "bin/otro").symlink_to("run"), (alpha / "bin/otro").unlink, "sobra: bin/otro"),
            ("permiso", lambda: (alpha / "bin/run").chmod(0o644), lambda: (alpha / "bin/run").chmod(0o755),
             "cambió su permiso: bin/run"),
            ("baja", (alpha / "LICENSE").unlink, lambda: (alpha / "LICENSE").write_text("MIT"), "falta: LICENSE"),
        ):
            with self.subTest(name):
                change()
                self.unchanged(1, "verify", text=("alpha: modificada", text, "beta: conforme"))
                undo()
                self.expect(0, "verify")

    def test_edited_record_does_not_hide_a_change(self):
        (self.installed("alpha") / "SKILL.md").write_text("x")
        record = self.state / "installed/alpha.manifest"
        record.write_text(tps.manifest(tps.scan(self.installed("alpha"))))
        self.unchanged(1, "verify", text=("alpha: modificada", "no se puede decir qué archivos"))
        record.write_text("basura\n")
        self.unchanged(1, "verify", text="alpha: modificada")

    def test_a_name_cannot_fake_the_fingerprint(self):
        """El nombre de un archivo podría imitar la línea de otro en el manifiesto."""
        alpha = self.installed("alpha")
        lines = tps.manifest(tps.scan(alpha)).splitlines()
        first, second = (line.split(" ", 2) for line in lines[:2])
        content = (alpha / first[2]).read_bytes()
        (alpha / first[2]).unlink()
        (alpha / second[2]).unlink()
        fake = f"{first[2]}\n{second[0]} {second[1]} {second[2]}"
        (alpha / fake).parent.mkdir(parents=True, exist_ok=True)
        (alpha / fake).write_bytes(content)
        self.unchanged(1, "verify", text="alpha: modificada")

    def test_unreadable_record(self):
        record = "a\n"
        self.catalog["skills"][0]["versions"][0]["fingerprint"] = sha(record)
        self.review("alpha", self.new, fingerprint=sha(record))
        self.save()
        (self.state / "installed/alpha.manifest").write_text(record)
        self.unchanged(1, "verify", text=("alpha: modificada", "no se puede decir qué archivos"))

    def test_a_record_cannot_alter_the_terminal(self):
        name = "\x1b[8m"
        (self.state / f"installed/{name}.manifest").write_text("x")
        self.installed(name).mkdir()
        output = self.unchanged(1, "verify", text="fuera de la selección")
        self.assertTrue(output.replace("\n", "").isprintable(), repr(output))

    def test_folder_replaced_by_a_link(self):
        self.installed("alpha").rename(self.temporary / "copia")
        self.installed("alpha").symlink_to(self.temporary / "copia")
        self.unchanged(1, "verify", text="alpha: modificada")

    def test_missing_or_omitted(self):
        shutil.rmtree(self.installed("alpha"))
        self.unchanged(1, "verify", text=("alpha: faltante", "install"))
        personal = self.config / "skills/alpha/SKILL.md"
        personal.parent.mkdir(parents=True)
        personal.write_text(SKILL)
        self.unchanged(0, "verify", text=("alpha: omitida por duplicado", "skill personal"))
        (self.state / "installed/alpha.manifest").unlink()
        self.installed("alpha").mkdir()
        self.unchanged(1, "verify", text=("alpha: faltante", "no la instaló este script"))

    def test_outdated(self):
        self.selection({"alpha": self.old, "beta": self.new})
        # Un compañero cambió la selección y aquí sigue la otra versión, intacta.
        self.unchanged(1, "verify", text=("alpha: desactualizada", "install"))
        self.catalog["skills"][0]["versions"][0]["status"] = "previous"
        self.selection({"alpha": self.new, "beta": self.new})
        newest = self.real("alpha", self.old, label="v3", fingerprint="1" * 64)
        newest.update(commit="9" * 40, review="reviews/alpha-9999999.md")
        self.review("alpha", "9" * 40, fingerprint="1" * 64)
        self.catalog["skills"][0]["versions"].insert(0, newest)
        self.save()
        self.unchanged(1, "verify", text=("alpha: desactualizada", "v2", "v3", "update"))
        (self.installed("alpha") / "SKILL.md").write_text("x")
        self.unchanged(1, "verify", text=("alpha: modificada", "más nueva, v3"))

    def test_retired_goes_first(self):
        self.catalog["skills"][0]["versions"][0].update(
            status="retired", retired={"date": "2026-12-27", "reason": "Filtraba datos"})
        self.save()
        self.unchanged(1, "verify", text=("alpha: retirada", "Filtraba datos", "remove alpha"))
        (self.installed("alpha") / "SKILL.md").write_text("x")
        self.unchanged(1, "verify", text="alpha: retirada")
        shutil.rmtree(self.installed("alpha"))
        self.unchanged(1, "verify", text="alpha: retirada")

    def test_installed_copy_was_retired(self):
        """El equipo ya eligió otra versión, pero aquí sigue la retirada."""
        self.selection({"alpha": self.old, "beta": self.new})
        self.catalog["skills"][0]["versions"][0].update(
            status="retired", retired={"date": "2026-12-27", "reason": "Filtraba datos"})
        self.save()
        self.unchanged(1, "verify", text=("alpha: retirada", "v2", "Filtraba datos"))

    def test_excluded_later(self):
        self.catalog["skills"][0].update(status="excluded", versions=[], excluded={
            "reason": "Cambió de licencia", "date": "2026-12-27", "review": "reviews/gamma-ddddddd.md"})
        self.review("alpha", "d" * 40)
        self.catalog["skills"][0]["excluded"]["review"] = "reviews/alpha-ddddddd.md"
        self.save()
        self.unchanged(1, "verify", text=("alpha: retirada", "Cambió de licencia"))

    def test_settings(self):
        self.save(settings={"env": {}})
        self.unchanged(1, "verify", text=("alpha: conforme", "beta: conforme", '"BETA_VERSION": "1.2.0"',
                                          '"alpha": "user-invocable-only"'))

    def test_installed_but_no_longer_chosen(self):
        self.selection({"beta": self.new})
        self.unchanged(1, "verify", text=("alpha", "fuera de la selección", "remove alpha"))

    def test_nothing_chosen(self):
        self.reset({})
        self.unchanged(0, "verify", text="no tiene skills elegidas")


class Update(Project):
    def setUp(self):
        super().setUp()
        self.catalog["skills"][0]["versions"][1]["license"]["id"] = "BSD-3-Clause"
        self.save()
        self.selection({"alpha": self.old, "beta": self.new})
        self.expect(0, "install", "--yes")
        self.latest = self.catalog["skills"][0]["versions"][0]["fingerprint"]

    def test_moves_to_the_current_version(self):
        self.unchanged(3, "update", text=("alpha: v1 → v2", "BSD-3-Clause", "MIT", "Licencia"))
        before = self.fingerprint("beta")
        self.expect(0, "update", "--yes")
        self.assertEqual(self.fingerprint("alpha"), self.latest)
        self.assertEqual(self.selection(), {"alpha": self.new, "beta": self.new})
        self.assertEqual(self.fingerprint("beta"), before)
        self.expect(0, "verify")
        self.unchanged(0, "update", text="vigente")

    def test_what_changes_while_asking_is_not_lost(self):
        note = self.installed("alpha") / "notas.md"
        for command in ("update", "remove"):
            with self.subTest(command):
                self.while_asking(lambda: note.write_text("mías"), 2, command, "alpha", text="cambió")
                self.assertEqual(note.read_text(), "mías")
                self.assertEqual(self.selection(), {"alpha": self.old, "beta": self.new})
                note.unlink()
                self.expect(1, "verify", text="alpha: desactualizada")

    def test_shows_what_changes(self):
        new = self.catalog["skills"][0]["versions"][0]
        new["sends"] = [{"what": "Tu proyecto", "to": "Fabricante", "enable": "Siempre"}]
        new["services"] = ["Servicio Dos"]
        new["downloads"] = [{"name": "alpha-cli", "from": "npm", "version": "3.0.0"}]
        self.save()
        self.unchanged(3, "update", "alpha", text=("Tu proyecto", "Servicio Dos", "alpha-cli 3.0.0"))

    def test_local_changes_need_an_explicit_option(self):
        (self.installed("alpha") / "SKILL.md").write_text("mi cambio")
        self.unchanged(1, "update", "alpha", "--yes", text="--discard-changes")
        self.unchanged(3, "update", "alpha", "--discard-changes", text="Se pierden")
        self.expect(0, "update", "alpha", "--discard-changes", "--yes")
        self.assertEqual(self.fingerprint("alpha"), self.latest)
        # También repone una que ya estaba en la versión vigente.
        (self.installed("alpha") / "SKILL.md").write_text("mi cambio")
        self.expect(0, "update", "alpha", "--discard-changes", "--yes")
        self.assertEqual(self.fingerprint("alpha"), self.latest)

    def share_a_setting(self):
        """alpha y beta pasan a depender de la misma variable, y ambas tienen una versión nueva."""
        for skill in self.catalog["skills"][:2]:
            skill["versions"][0]["settings"] = {"SHARED": "2"}
        beta = self.catalog["skills"][1]
        newest = self.real("beta", self.old, label="v2", settings={"SHARED": "2"},
                           license={"id": "Apache-2.0", "file": "LICENSE", "added": True})
        beta["versions"][0].update(status="previous", settings={})
        beta["versions"].insert(0, newest)
        self.settings["env"] = {"SHARED": "2"}
        self.save()

    def test_a_retired_skill_does_not_hold_back_the_others(self):
        self.share_a_setting()
        for version in self.catalog["skills"][1]["versions"]:
            version.update(status="retired", retired={"date": "2026-12-27", "reason": "Filtraba datos"})
        self.save()
        self.expect(1, "update", "--yes", text=("alpha: v1 → v2", "beta", "Filtraba datos"))
        self.assertEqual(self.selection(), {"alpha": self.new, "beta": self.new})

    def test_skills_with_a_common_setting_move_together(self):
        self.share_a_setting()
        self.save(settings={**self.settings, "env": {"SHARED": "1"}})
        output = self.unchanged(1, "update", "alpha", "--yes", text='"SHARED": "2"')
        self.assertEqual(output.count('"SHARED"'), 1)
        self.save()
        (self.installed("beta") / "SKILL.md").write_text("mi cambio")
        # Perder los cambios de una que no se nombró nunca queda implícito.
        for extra in ((), ("--discard-changes",)):
            self.unchanged(1, "update", "alpha", "--yes", *extra, text=("beta", "junto con alpha", "--discard-changes"))
        shutil.copy(self.origin.folder / "skills/beta/SKILL.md", self.installed("beta"))
        self.unchanged(3, "update", "alpha", text=("alpha: v1 → v2", "beta: v1 → v2", "juntas"))
        self.expect(0, "update", "alpha", "--yes")
        self.assertEqual(self.selection(), {"alpha": self.new, "beta": self.old})

    def test_a_failure_leaves_the_whole_group(self):
        self.share_a_setting()
        beta = self.catalog["skills"][1]["versions"][0]
        beta["fingerprint"] = "0" * 64
        self.review("beta", self.old, fingerprint="0" * 64)
        self.save()
        self.unchanged(2, "update", "alpha", "--yes", text="huella")

    def test_failures(self):
        self.unchanged(1, "update", "gamma", "omega", "--yes", text=("gamma", "omega"))
        self.patch("fetch_skill", mock.Mock(side_effect=tps.Stop("sin red")))
        self.unchanged(2, "update", "--yes", text="sin red")

    def test_a_folder_that_cannot_be_put_back_leaves_one_whole_version(self):
        """La copia nueva que no se puede sacar, o la anterior que no puede volver, queda con su registro."""
        real = tps.ignore_text
        for name, broken, moves, state in (
            ("la nueva no sale", ("selection.json",), lambda source, target: target.parent.name == "new", "v2"),
            ("la anterior no vuelve", (), lambda source, target: source.parent.name == "old", "v2"),
            ("no vuelve a su lugar", ("selection.json",), lambda source, target: source.parent.name == "previous"
             and target.parent.name == "skills", None),
        ):
            with self.subTest(name):
                self.reset({"alpha": self.old, "beta": self.new})
                self.expect(0, "install", "--yes")
                before, calls = self.snapshot(), []

                def second(*args):
                    calls.append(args)
                    if len(calls) == 2:
                        raise PermissionError(1, "Operation not permitted", ".gitignore")
                    return real(*args)

                with self.failing(*broken, moves=moves), mock.patch.object(tps, "ignore_text", second):
                    output = self.expect(2, "update", "alpha", "--yes", text="Operation not permitted")
                self.names_what_changed(before, output)
                record = (self.state / "installed/alpha.manifest").read_text()
                if state:
                    self.assertEqual(sha(record), self.fingerprint("alpha"))
                self.expect(0, "install", "--yes")
                self.expect(0 if self.selection()["alpha"] == self.new else 1, "verify", text="beta: conforme")
                self.assertEqual(self.fingerprint("alpha"), sha((self.state / "installed/alpha.manifest").read_text()))

    def cut_at_the_end(self):
        """Falla el último paso de un cambio, cuando ya se hizo todo lo demás."""
        real, calls = tps.ignore_text, []

        def second(*args):
            calls.append(args)
            if len(calls) == 2:
                raise PermissionError(1, "Operation not permitted", ".gitignore")
            return real(*args)
        return mock.patch.object(tps, "ignore_text", second)

    def test_a_leftover_record_does_not_stop_the_rest(self):
        """El de una skill cuya carpeta ya no existe no protege nada: lo demás vuelve igual."""
        (self.installed("alpha") / "SKILL.md").write_text("mis cambios")
        leftover = self.state / "installed/omega.manifest"
        leftover.write_text("x")
        before = self.snapshot()
        with self.failing(moves=lambda source, target: target == leftover), self.cut_at_the_end():
            output = self.expect(2, "update", "alpha", "--discard-changes", "--yes")
        self.names_what_changed(before, output)
        before.pop(".claude/third-party-skills/installed/omega.manifest")
        self.assertEqual(self.snapshot(), before)

    def test_a_record_that_cannot_be_read_is_never_missing(self):
        """Uno enorme, sin permiso de lectura o que es un enlace."""
        record, other = self.state / "installed/alpha.manifest", self.temporary / "ajeno"
        good = record.read_bytes()
        self.remember_downloads()

        def link():
            record.unlink()
            other.write_bytes(good)
            record.symlink_to(other)

        for name, spoil in (("enorme", lambda: record.write_bytes(b"x" * (tps.READ_LIMIT + 1))),
                            ("sin permiso", lambda: record.chmod(0)), ("enlace", link)):
            with self.subTest(name):
                self.reset({"alpha": self.old, "beta": self.new})
                self.expect(0, "install", "--yes")
                spoil()
                before, installed = record.lstat(), self.snapshot(self.installed("alpha"))
                for failure in (self.failing(moves=lambda source, target: target.parent == record.parent),
                                self.cut_at_the_end()):
                    with failure:
                        output = self.expect(2, "update", "alpha", "--yes", text="Operation not permitted")
                    self.assertNotIn("No se pudo dejar como estaba", output)
                    self.assertTrue(os.path.samestat(record.lstat(), before))
                    self.assertEqual(record.lstat().st_mode, before.st_mode)
                    self.assertEqual(self.snapshot(self.installed("alpha")), installed)
                self.expect(0, "update", "alpha", "--yes")
                self.assertFalse(record.is_symlink())
                self.assertEqual(sha(record.read_text()), self.latest)
        self.assertEqual(other.read_bytes(), good)

    def test_a_damaged_record_is_replaced_in_its_place(self):
        """Apartarlo antes de escribir el nuevo podía dejar la skill sin registro, como si fuera propia."""
        record = self.state / "installed/alpha.manifest"
        record.write_bytes(b"\xff\xfe")
        self.remember_downloads()
        with self.failing(moves=lambda source, target: target.parent == record.parent):
            self.unchanged(2, "update", "alpha", "--yes", text="Operation not permitted")
        self.assertEqual(record.read_bytes(), b"\xff\xfe")

    def test_not_installed_here_only_moves_the_selection(self):
        shutil.rmtree(self.installed("alpha"))
        self.patch("fetch_skill", mock.Mock(side_effect=AssertionError("no debe descargar")))
        self.expect(0, "update", "alpha", "--yes", text="No está instalada en esta máquina")
        self.assertEqual(self.selection()["alpha"], self.new)
        self.assertFalse(self.installed("alpha").exists())

    def test_leaves_a_retired_version(self):
        self.catalog["skills"][0]["versions"][1].update(
            status="retired", retired={"date": "2026-12-27", "reason": "Filtraba datos"})
        self.save()
        self.expect(0, "update", "alpha", "--yes")
        self.assertEqual(self.fingerprint("alpha"), self.latest)
        self.catalog["skills"][0]["versions"][0].update(
            status="retired", retired={"date": "2026-12-27", "reason": "También"})
        self.save()
        self.unchanged(1, "update", "alpha", "--yes", text=("También", "remove alpha"))

    def test_same_content_needs_no_download(self):
        beta = self.catalog["skills"][1]["versions"]
        beta[0]["status"] = "previous"
        beta.insert(0, self.real("beta", self.old, label="v9", settings={},
                                 license={"id": "Apache-2.0", "file": "LICENSE", "added": True}))
        self.save()
        self.patch("fetch_skill", mock.Mock(side_effect=AssertionError("no debe descargar")))
        self.expect(1, "verify", text="beta: desactualizada")
        self.expect(0, "update", "beta", "--yes", text="contenido no cambia")
        self.assertEqual(self.selection()["beta"], self.old)

    def test_interruptions(self):
        self.remember_downloads()
        self.share_a_setting()

        def outdated():
            self.reset({"alpha": self.old, "beta": self.new})
            self.expect(0, "install", "--yes")

        self.assertGreaterEqual(self.interrupt("update", "--yes", prepare=outdated), 10)


class Remove(Project):
    def test_removes_only_what_it_installed(self):
        ignore = self.project / ".claude/skills/.gitignore"
        ignore.parent.mkdir()
        for own in (None, "/borrador/\n"):
            with self.subTest(own):
                if own:
                    ignore.write_text(own)
                before = self.snapshot()
                self.expect(0, "install", "alpha", "beta", "--yes")
                self.unchanged(3, "remove", "alpha", text=("alpha", "beta se apoya en ella"))
                self.expect(0, "remove", "alpha", "--yes")
                self.assertEqual(self.selection(), {"beta": self.new})
                self.assertEqual(self.expect(0, "verify").count("conforme"), 1)
                self.expect(0, "remove", "beta", "--yes")
                self.assertEqual(self.snapshot(), before)

    def test_local_changes_need_an_explicit_option(self):
        self.expect(0, "install", "alpha", "--yes")
        (self.installed("alpha") / "notas.md").write_text("mías")
        self.unchanged(1, "remove", "alpha", "--yes", text="--discard-changes")
        self.expect(0, "remove", "alpha", "--yes", "--discard-changes")
        self.assertFalse(self.installed("alpha").exists())

    def test_cleaning_never_changes_permissions_elsewhere(self):
        """La limpieza de Python da permisos a la carpeta que estorba, y sigue los enlaces."""
        outside = self.temporary / "ajena"
        outside.mkdir(mode=0o755)
        outside.chmod(0o755)
        self.expect(0, "install", "alpha", "--yes")
        locked = self.installed("alpha") / "ro"
        locked.mkdir()
        (locked / "enlace").symlink_to(outside)
        locked.chmod(0o555)
        self.expect(0, "remove", "alpha", "--yes", "--discard-changes")
        self.assertEqual(stat.S_IMODE(outside.stat().st_mode), 0o755)
        self.assertEqual([path.name for path in (self.state / ".work").iterdir()], ["lock"])

    def test_a_very_long_path_leaves_nothing_behind(self):
        """La ruta completa pasa del máximo del sistema recién al mover la skill a la carpeta de trabajo."""
        self.expect(0, "install", "alpha", "--yes")
        length = os.pathconf("/", "PC_PATH_MAX") - 31
        folder = str(self.installed("alpha"))
        while len(folder) + 261 < length:
            folder += "/" + "d" * 200
            os.mkdir(folder)
        with open(f"{folder}/{'f' * (length - len(folder) - 1)}", "w") as file:
            file.write("x")
        self.expect(0, "remove", "alpha", "--yes", "--discard-changes")
        self.assertEqual([path.name for path in (self.state / ".work").iterdir()], ["lock"])

    def test_closing_the_terminal_at_the_question(self):
        self.expect(0, "install", "alpha", "--yes")
        script = self.project / ".claude/scripts/third-party-skills.py"
        script.parent.mkdir()
        shutil.copy(SCRIPT, script)
        terminal, own = os.openpty()
        process = subprocess.Popen([sys.executable, str(script), "remove", "alpha"], stdin=own, stdout=own,
                                   stderr=own, start_new_session=True)
        os.close(own)
        shown = b""
        while "¿".encode() not in shown:
            shown += os.read(terminal, 4096)
        process.send_signal(signal.SIGHUP)
        os.close(terminal)
        self.assertEqual(process.wait(timeout=10), 2)
        self.assertTrue(self.installed("alpha").exists())

    def test_a_closed_output_does_not_change_the_result(self):
        """Como al usar `| head`: el código 2 diría que no quedó ningún cambio."""
        self.expect(0, "install", "alpha", "--yes")
        script = self.project / ".claude/scripts/third-party-skills.py"
        script.parent.mkdir()
        shutil.copy(SCRIPT, script)
        reader, output = os.pipe()
        os.close(reader)
        result = subprocess.run([sys.executable, str(script), "remove", "alpha", "--yes"], stdout=output,
                                stderr=subprocess.PIPE)
        os.close(output)
        self.assertEqual((result.returncode, result.stderr.decode()), (0, ""))
        self.assertFalse(self.installed("alpha").exists())

    @unittest.skipUnless(hasattr(os, "chflags"), "solo macOS y BSD bloquean archivos así")
    def test_cleaning_only_removes_the_lock(self):
        """Las otras marcas pueden ser del sistema, como las de iCloud, y quitarlas daría un error."""
        rest = self.state / ".work/resto"
        rest.mkdir(parents=True)
        (rest / "oculto").write_text("x")
        os.chflags(rest / "oculto", stat.UF_HIDDEN)
        (rest / "bloqueado").write_text("x")
        os.chflags(rest / "bloqueado", stat.UF_HIDDEN | stat.UF_IMMUTABLE)
        os.chflags(rest, stat.UF_IMMUTABLE)
        change, seen = os.chflags, []

        def record(target, flags, **options):
            seen.append((os.path.basename(target), flags))
            return change(target, flags, **options)

        with mock.patch.object(os, "chflags", record):
            self.expect(0, "install", "alpha", "--yes")
        self.assertEqual(sorted(seen), [("bloqueado", stat.UF_HIDDEN), ("resto", 0)])
        self.assertFalse(rest.exists())

    @unittest.skipUnless(hasattr(os, "chflags"), "solo macOS y BSD bloquean archivos así")
    def test_a_locked_file_leaves_nothing_behind(self):
        """La casilla «Bloqueado» de Finder impide borrar el archivo."""
        self.expect(0, "install", "alpha", "--yes")
        os.chflags(self.installed("alpha") / "SKILL.md", stat.UF_IMMUTABLE)
        self.expect(0, "remove", "alpha", "--yes")
        self.assertEqual([path.name for path in (self.state / ".work").iterdir()], ["lock"])
        self.expect(0, "install", "alpha", "--yes")

    def test_a_deleted_copy_does_not_claim_an_own_skill(self):
        self.expect(0, "install", "alpha", "--yes")
        shutil.rmtree(self.installed("alpha"))
        self.expect(0, "install", "beta", "--yes")
        self.installed("alpha").mkdir()
        (self.installed("alpha") / "SKILL.md").write_text("propia")
        self.run_script("update", "--yes", "--discard-changes")
        self.expect(0, "remove", "alpha", "--yes", "--discard-changes", text="no se toca")
        self.assertEqual((self.installed("alpha") / "SKILL.md").read_text(), "propia")
        self.assertNotIn("/alpha/", (self.project / ".claude/skills/.gitignore").read_text())

    def test_own_skill_stays(self):
        self.selection({"alpha": self.new})
        self.installed("alpha").mkdir(parents=True)
        (self.installed("alpha") / "SKILL.md").write_text("propia")
        self.expect(0, "remove", "alpha", "--yes", text="no se toca")
        self.assertEqual((self.installed("alpha") / "SKILL.md").read_text(), "propia")
        self.assertIsNone(self.selection())
        self.unchanged(1, "remove", "alpha", "--yes")

    def test_replaced_by_a_link(self):
        self.expect(0, "install", "alpha", "--yes")
        self.installed("alpha").rename(self.temporary / "copia")
        self.installed("alpha").symlink_to(self.temporary / "copia")
        self.expect(0, "remove", "alpha", "--yes", "--discard-changes")
        self.expect(0, "install", "beta", "--yes")
        self.assertFalse(os.path.lexists(self.installed("alpha")))
        self.assertTrue((self.temporary / "copia/SKILL.md").is_file())

    def test_a_record_that_cannot_be_put_back_does_not_leave_an_own_skill(self):
        self.expect(0, "install", "alpha", "beta", "--yes")
        before, real, calls = self.snapshot(), tps.ignore_text, []

        def second(*args):
            calls.append(args)
            if len(calls) == 2:
                raise PermissionError(1, "Operation not permitted", ".gitignore")
            return real(*args)

        with self.failing(moves=lambda source, target: source.name == "alpha.manifest" and source.parent.name == "old"), \
                mock.patch.object(tps, "ignore_text", second):
            output = self.expect(2, "remove", "alpha", "--yes")
        self.names_what_changed(before, output)
        self.expect(0, "install", "alpha", "--yes")
        self.expect(0, "verify")

    def test_a_record_that_cannot_be_put_back_only_stops_its_skill(self):
        """beta vuelve entera, aunque el registro de alpha no pueda volver."""
        self.expect(0, "install", "alpha", "beta", "--yes")
        for lost, whole in (("alpha", "beta"), ("beta", "alpha")):
            with self.subTest(lost):
                self.expect(0, "install", "alpha", "beta", "--yes")
                before, real, calls = self.snapshot(), tps.ignore_text, []

                def second(*args):
                    calls.append(args)
                    if len(calls) == 2:
                        raise PermissionError(1, "Operation not permitted", ".gitignore")
                    return real(*args)

                with self.failing(moves=lambda source, target: source.name == f"{lost}.manifest"
                                  and source.parent.name == "old"), mock.patch.object(tps, "ignore_text", second):
                    output = self.expect(2, "remove", "alpha", "beta", "--yes")
                self.names_what_changed(before, output)
                self.assertNotIn(f".claude/skills/{whole}", output.split("No se pudo dejar como estaba: ")[1])
                self.assertFalse(self.installed(lost).exists())
                self.expect(1, "verify", text=f"{whole}: instalada fuera de la selección")
                self.assertTrue((self.state / f"installed/{whole}.manifest").exists())
                self.assertIn(f"/{whole}/", (self.project / ".claude/skills/.gitignore").read_text())

    def test_a_strange_name_never_reaches_a_folder(self):
        victim = self.project / "src"
        victim.mkdir()
        (victim / "main.py").write_text("código")
        self.selection({"../../src": self.new, "alpha\n!/x": self.new, "alpha": self.new})
        (self.project / ".claude/src.manifest").write_text("x")
        self.expect(0, "remove", "../../src", "--yes", "--discard-changes")
        self.assertEqual((victim / "main.py").read_text(), "código")
        self.assertNotIn("!/x", (self.project / ".claude/skills/.gitignore").read_text())

    def test_nothing_to_remove(self):
        (self.project / "importante").write_text("x")
        self.unchanged(1, "remove", "alpha", "omega", "../../importante", "--yes", text=("alpha", "omega"))
        self.unchanged(2, "remove", "--yes")

    def test_no_longer_chosen_or_unknown_to_the_catalog(self):
        self.expect(0, "install", "alpha", "beta", "--yes")
        self.selection({"beta": self.new})
        self.expect(0, "remove", "alpha", "--yes")
        self.catalog["skills"].pop(1)
        self.save()
        self.unchanged(1, "remove", "beta", "--yes", text="--discard-changes")
        self.expect(0, "remove", "beta", "--yes", "--discard-changes")
        self.assertFalse(self.installed("beta").exists())

    def test_interruptions(self):
        self.remember_downloads()

        def complete():
            self.reset({"alpha": self.new, "beta": self.new})
            self.expect(0, "install", "--yes")

        self.assertGreaterEqual(self.interrupt("remove", "alpha", "--yes", prepare=complete), 4)


class Published(Project):
    """Prepara otra copia de la base, con un catálogo que puede ser más nuevo."""

    def setUp(self):
        super().setUp()
        self.selection({"alpha": self.old, "beta": self.new})
        self.expect(0, "install", "--yes")
        self.incoming = copy.deepcopy(self.catalog)
        self.base = self.temporary / "base"

    def publish(self, state=None):
        """Deja en self.base una copia de la base con el catálogo nuevo."""
        state = state or self.base / ".claude/third-party-skills"
        shutil.rmtree(state, ignore_errors=True)
        shutil.copytree(self.state / "reviews", state / "reviews")
        (state / "catalog.json").write_text(json.dumps(self.incoming), encoding="utf-8")
        return state

    def evolve(self):
        """Una skill nueva, una versión nueva con otra licencia y un retiro."""
        self.incoming["updated"] = "2027-01-15"
        alpha, beta = self.incoming["skills"][:2]
        alpha["versions"][0]["status"] = "previous"
        alpha["versions"].insert(0, self.version("alpha", "8" * 40, label="v3", license={
            "id": "GPL-3.0", "file": "LICENSE", "added": False}))
        beta["versions"][0].update(status="retired", retired={"date": "2027-01-10", "reason": "Filtraba datos"})
        self.incoming["skills"].append(self.skill("epsilon", [self.version("epsilon", "7" * 40)]))
        state = self.publish()
        for name, commit in (("alpha", "8" * 40), ("epsilon", "7" * 40)):
            self.review(name, commit)
            (self.state / f"reviews/{name}-{commit[:7]}.md").rename(state / f"reviews/{name}-{commit[:7]}.md")


class Refresh(Published):
    BASE = "https://github.com/acme/base"

    def test_shows_and_applies(self):
        self.evolve()
        output = self.unchanged(3, "refresh", "--from", self.base, text=(
            "15-01-2027", "epsilon", "v3", "GPL-3.0", "Filtraba datos", "tu selección"))
        self.assertNotIn("se perder", output)
        kept = {name: value for name, value in self.snapshot().items() if "third-party-skills/catalog.json" not in name}
        self.expect(0, "refresh", "--from", self.base, "--yes", text="verify")
        after = self.snapshot()
        self.assertEqual({name: after[name] for name in kept}, kept)
        self.assertEqual(sorted(set(after) - set(kept)), [
            ".claude/third-party-skills/catalog.json", ".claude/third-party-skills/reviews/alpha-8888888.md",
            ".claude/third-party-skills/reviews/epsilon-7777777.md"])
        self.assertEqual(json.loads((self.state / "catalog.json").read_text()), self.incoming)
        self.expect(1, "verify", text=("alpha: desactualizada", "beta: retirada", "Filtraba datos"))
        self.unchanged(0, "refresh", "--from", self.base, text="al día")

    def test_from_the_repository_of_the_base(self):
        origin = Origin(self.temporary / "remote")
        self.patch("clone_url", lambda repository: origin.folder.as_uri() if repository == self.BASE else "file:///no")
        origin.commit({"README.md": "x"})
        self.unchanged(2, "refresh", "--yes", text="third-party-skills")
        self.evolve()
        shutil.copytree(self.base / ".claude", origin.folder / ".claude")
        commit = origin.commit()
        self.unchanged(3, "refresh", text=(self.BASE, commit[:7]))
        self.expect(0, "refresh", "--from", self.BASE, "--yes")
        self.unchanged(0, "refresh", text="al día")

    def test_warns_about_what_would_be_lost(self):
        self.incoming["updated"] = "2026-11-01"
        self.incoming["skills"][0]["versions"].pop()
        self.incoming["skills"].pop(3)
        self.publish()
        self.unchanged(3, "refresh", "--from", self.base, text=(
            "más antiguo", "alpha v1", "se perder", "delta", "tu selección"))
        (self.state / "reviews/propio.md").write_text("nota")
        before = self.snapshot(self.state / "reviews")
        self.expect(0, "refresh", "--from", self.base, "--yes")
        self.assertEqual(self.snapshot(self.state / "reviews"), before)

    def test_shows_every_change_in_a_known_version(self):
        self.incoming["source"]["repository"] = "https://github.com/otra/base"
        alpha = self.incoming["skills"][0]
        alpha.update(repository="https://github.com/otra/skills", notes=["Aviso nuevo"], activation="auto")
        alpha["versions"][0]["fingerprint"] = "2" * 64
        state = self.publish()
        path = state / alpha["versions"][0]["review"]
        before = self.catalog["skills"][0]["versions"][0]["fingerprint"]
        path.write_text(path.read_text().replace(before, "2" * 64))
        self.unchanged(3, "refresh", "--from", self.base, text=(
            "https://github.com/otra/base", "https://github.com/otra/skills", "Aviso nuevo", "Huella",
            "Se usa: solo con /alpha → con /alpha o sola"))

    def test_a_change_is_never_silent(self):
        self.incoming["otros"] = {"x": 1}
        self.publish()
        self.unchanged(3, "refresh", "--from", self.base, text="datos menores del catálogo")

    def test_rejects_an_invalid_base(self):
        self.unchanged(2, "refresh", "--from", self.temporary / "no-existe", "--yes")
        self.unchanged(2, "refresh", "--from", "https://skills.sh/acme/base", "--yes")
        for change, text in (
            (lambda c: c.update(schema=2), "actualiza la base"),
            (lambda c: c["skills"][0]["versions"][0].pop("approved"), "approved"),
            (lambda c: c["skills"][0]["versions"][0].update(review="../../../secreto.md"), "review"),
            (lambda c: c["skills"][0].update(purpose="x\x1b]0;y"), "purpose"),
        ):
            with self.subTest(text):
                self.incoming = copy.deepcopy(self.catalog)
                change(self.incoming)
                self.publish()
                self.unchanged(1, "refresh", "--from", self.base, "--yes", text=text)

    def test_repairs_a_file_that_is_not_text(self):
        """En la base, uno dañado se reescribe. Antes de confirmar, solo lo dice."""
        self.publish()
        for name in (f"reviews/alpha-{self.new[:7]}.md", "catalog.json"):
            with self.subTest(name):
                path = self.state / name
                good = path.read_bytes()
                path.write_bytes(good + b"\xf3")
                self.unchanged(1, "validate", text=name)
                self.unchanged(3, "refresh", "--from", self.base)
                self.expect(0, "refresh", "--from", self.base, "--yes")
                self.assertEqual(path.read_bytes() if name != "catalog.json" else json.loads(path.read_text()),
                                 good if name != "catalog.json" else self.incoming)
                self.unchanged(0, "validate")

    def test_never_touches_other_files(self):
        """Una ficha disponible con `excluded` podía nombrar cualquier archivo para borrarlo o reescribirlo."""
        outside = self.temporary / "ajeno.md"
        outside.write_text("mío")
        good, bad = copy.deepcopy(self.catalog), copy.deepcopy(self.catalog)
        for target in ("selection.json", "../settings.json", str(outside)):
            bad["skills"][0]["excluded"] = {"review": target}
            for name, local, incoming in (("en la base", good, bad), ("en el proyecto", bad, good)):
                with self.subTest(target=target, name=name):
                    self.save(local)
                    self.incoming = {**incoming, "updated": "2027-01-15"}
                    self.publish()
                    before = {**self.snapshot(), "ajeno": outside.read_text()}
                    before.pop(".claude/third-party-skills/catalog.json")
                    self.run_script("refresh", "--from", self.base, "--yes")
                    after = {**self.snapshot(), "ajeno": outside.read_text()}
                    after.pop(".claude/third-party-skills/catalog.json")
                    self.assertEqual(after, before)

    def test_only_reads_what_the_catalog_cites(self):
        self.incoming["updated"] = "2027-01-15"
        reviews = self.publish() / "reviews"
        (reviews / "no-citado.md").mkdir()  # leerlo fallaría
        self.unchanged(3, "refresh", "--from", self.base)
        cited = reviews / f"alpha-{self.new[:7]}.md"
        cited.unlink()
        cited.symlink_to(os.devnull)
        self.unchanged(1, "refresh", "--from", self.base, text=(cited.name, "no es un archivo común"))

    def test_what_changes_while_asking_is_not_lost(self):
        self.evolve()
        catalog = self.state / "catalog.json"
        mine = catalog.read_text() + "\n"
        self.while_asking(lambda: catalog.write_text(mine), 2, "refresh", "--from", self.base, text="cambió")
        self.assertEqual(catalog.read_text(), mine)

    def test_repairs_a_broken_catalog(self):
        self.publish()
        self.catalog["skills"][0]["versions"][0].pop("approved")
        self.save()
        self.expect(0, "refresh", "--from", self.base, "--yes", text="no se puede comparar")
        self.expect(1, "verify", text="alpha: desactualizada")
        (self.state / "catalog.json").write_text("{")
        self.unchanged(1, "refresh", "--yes", text="--from")
        self.expect(0, "refresh", "--from", self.base, "--yes")

    def test_interruptions(self):
        self.evolve()
        before = {path: path.read_bytes() for path in self.state.rglob("*.*") if path.is_file()}

        def restore():
            for path in (self.state / "reviews").iterdir():
                if path not in before:
                    path.unlink()
            for path, content in before.items():
                path.write_bytes(content)

        self.assertGreaterEqual(self.interrupt("refresh", "--from", self.base, "--yes", prepare=restore), 6)

    def test_the_base_never_loses_a_review(self):
        """Trae los nuevos y los corregidos. Los que el otro catálogo no cita quedan, y el plan no los nombra."""
        self.evolve()
        self.incoming["skills"][0]["versions"].pop()
        self.incoming["skills"].pop(3)
        state = self.base / ".claude/third-party-skills"
        (state / "catalog.json").write_text(json.dumps(self.incoming))
        left = [f"alpha-{self.old[:7]}.md", "delta-eeeeeee.md"]
        for name in left:
            (state / "reviews" / name).unlink()
        corrected = f"beta-{self.new[:7]}.md"
        (state / "reviews" / corrected).write_text((state / "reviews" / corrected).read_text() + "Corregido.\n")
        output = self.unchanged(3, "refresh", "--from", self.base, text=corrected)
        before = self.snapshot(self.state / "reviews")
        self.expect(0, "refresh", "--from", self.base, "--yes")
        after = self.snapshot(self.state / "reviews")
        self.assertEqual(sorted(set(after) - set(before)), ["alpha-8888888.md", "epsilon-7777777.md"])
        self.assertEqual([name for name in before if after.get(name) != before[name]], [corrected])
        for name in left:
            self.assertNotIn(name, output)
            self.assertIn(name, after)
        self.unchanged(0, "refresh", "--from", self.base, text="al día")


class Cleanup(Published):
    """Traer el catálogo en un proyecto que todavía tiene los análisis copiados."""

    COPIES = 5  # dos versiones de alpha, una de beta, una de delta y la exclusión de gamma
    HEADER = "Análisis que se borrarán"

    def setUp(self):
        super().setUp()
        self.publish()
        shutil.rmtree(self.state / "tests")
        self.reviews = self.state / "reviews"
        self.names = sorted(path.name for path in self.reviews.iterdir())
        self.assertEqual(len(self.names), self.COPIES)

    def rest(self, *skip):
        """Todo lo del proyecto, salvo los análisis y lo que se indique."""
        return {name: value for name, value in self.snapshot().items()
                if "/reviews/" not in name and not name.endswith(skip or "\0")}

    def left(self):
        return sorted(path.name for path in self.reviews.iterdir()) if self.reviews.exists() else []

    def marked(self, output):
        """{análisis: lo que el plan dice de él}."""
        lines = output.split(self.HEADER)[1].splitlines()[1:]
        listed = [line[4:] for line in lines if line.startswith("  - ")]
        return dict(line.replace("reviews/", "").partition(".md")[::2] for line in listed)

    def test_removes_the_copies_even_if_nothing_else_changes(self):
        catalog = self.state / "catalog.json"
        catalog.write_text(json.dumps(self.catalog, indent=4))  # con otro formato: es el mismo catálogo
        output = self.unchanged(3, "refresh", "--from", self.base, text="El catálogo no cambia")
        self.assertEqual(self.marked(output), {name[:-3]: "" for name in self.names})
        before, verified = self.rest(), self.run_script("verify")
        self.expect(0, "refresh", "--from", self.base, "--yes", text=f"{self.COPIES} análisis")
        self.assertEqual(self.left(), [])
        self.assertEqual(self.rest(), before)
        self.unchanged(0, "refresh", "--from", self.base, text="al día")
        self.unchanged(0, "validate", text=f"Sin comprobar: {self.COPIES} análisis")
        self.assertEqual(self.run_script("verify"), verified)

    def test_points_out_what_would_be_lost(self):
        """Uno que la persona cambió y uno que la base ya no cita. Lo que ningún catálogo cita no se lee ni se toca."""
        mine, forgotten = f"alpha-{self.new[:7]}", f"alpha-{self.old[:7]}"
        path = self.reviews / f"{mine}.md"
        path.write_text(path.read_text() + "Mi nota.\n")
        self.incoming["skills"][0]["versions"].pop()
        state = self.publish()
        (state / f"reviews/{mine}.md").write_text(path.read_text().replace("Mi nota.\n", ""))
        (state / f"reviews/{forgotten}.md").unlink()
        (self.reviews / "propio.md").write_text("nota")
        (self.reviews / "carpeta.md").mkdir()  # leerla fallaría
        marks = self.marked(self.unchanged(3, "refresh", "--from", self.base))
        self.assertIn("distinto al de la base", marks.pop(mine))
        self.assertIn("la base ya no lo cita", marks.pop(forgotten).lower())
        self.assertEqual(marks, {name[:-3]: "" for name in self.names if name[:-3] not in (mine, forgotten)})
        before = self.rest("catalog.json")
        self.expect(0, "refresh", "--from", self.base, "--yes")
        self.assertEqual(self.left(), ["carpeta.md", "propio.md"])
        self.assertEqual(self.rest("catalog.json"), before)

    def test_takes_the_catalog_and_saves_no_review(self):
        self.evolve()
        output = self.unchanged(3, "refresh", "--from", self.base, text=("15-01-2027", "epsilon", "v3", self.HEADER))
        self.assertEqual(sorted(self.marked(output)), [name[:-3] for name in self.names])  # no los que nunca tuvo
        before = self.rest("catalog.json")
        self.expect(0, "refresh", "--from", self.base, "--yes", text=(f"{self.COPIES} análisis", "verify"))
        self.assertEqual((self.left(), self.rest("catalog.json")), ([], before))
        self.assertEqual(json.loads((self.state / "catalog.json").read_text()), self.incoming)
        self.incoming["updated"] = "2027-02-01"
        (self.base / ".claude/third-party-skills/catalog.json").write_text(json.dumps(self.incoming))
        self.assertNotIn(self.HEADER, self.unchanged(3, "refresh", "--from", self.base, text="01-02-2027"))
        self.expect(0, "refresh", "--from", self.base, "--yes")
        self.assertEqual(self.left(), [])
        self.unchanged(0, "refresh", "--from", self.base, text="al día")

    def test_a_failure_halfway_undoes_everything(self):
        self.evolve()
        (self.reviews / self.names[0]).chmod(0o600)
        (self.reviews / self.names[1]).chmod(0o755)
        (self.reviews / self.names[2]).write_bytes(b"\xf3")  # ni UTF-8 ni conforme: vuelve igual
        before, real, writes = self.snapshot(), tps.write_text, self.COPIES + 1
        for late in (False, True):
            for point in range(1, writes + 1):
                calls = []

                def cut(path, *more):
                    calls.append(path.name)
                    if len(calls) == point and not late:
                        raise KeyboardInterrupt
                    real(path, *more)
                    if len(calls) == point:
                        raise KeyboardInterrupt

                with self.subTest(late=late, point=point), mock.patch.object(tps, "write_text", cut):
                    self.expect(2, "refresh", "--from", self.base, "--yes")
                    self.assertEqual(self.snapshot(), before)
        with mock.patch.object(tps, "write_text", mock.Mock(side_effect=real)) as counted:
            self.expect(0, "refresh", "--from", self.base, "--yes")
        # El catálogo va al final: si se corta la luz, los que queden todavía calzan con el suyo.
        self.assertEqual([call[0][0].name for call in counted.call_args_list], [*self.names, "catalog.json"])

    def test_a_lasting_failure_undoes_the_rest(self):
        """Un archivo bloqueado no se puede borrar ni reponer: los demás vuelven igual."""
        self.evolve()
        before, real = self.snapshot(), tps.write_text
        for name in (*self.names, "catalog.json"):
            def broken(path, *more):
                if path.name == name:
                    raise PermissionError(1, "Operation not permitted", str(path))
                real(path, *more)

            with self.subTest(name), mock.patch.object(tps, "write_text", broken):
                output = self.expect(2, "refresh", "--from", self.base, "--yes", text="Operation not permitted")
                self.assertNotIn("No se pudo dejar como estaba", output)
                self.assertEqual(self.snapshot(), before)

    def test_an_interruption_while_undoing_does_not_cut_it(self):
        """Llega cuando ya se deshacía por otra falla."""
        self.evolve()
        before, real = self.snapshot(), tps.write_text
        for late in (False, True):
            for point in range(1, self.COPIES + 1):
                calls = []

                def cut(path, text, *more):
                    if path.name == "catalog.json":
                        raise PermissionError(1, "Operation not permitted", str(path))
                    if text is not None:
                        calls.append(path)
                        if len(calls) == point and not late:
                            raise KeyboardInterrupt
                    real(path, text, *more)
                    if text is not None and len(calls) == point:
                        raise KeyboardInterrupt

                with self.subTest(late=late, point=point), mock.patch.object(tps, "write_text", cut):
                    self.expect(2, "refresh", "--from", self.base, "--yes",
                                text="Interrumpido. Lo que estaba a medias quedó como antes.")
                    self.assertEqual(self.snapshot(), before)

    def test_an_interruption_does_not_hide_what_was_lost(self):
        self.evolve()
        real, lost = tps.write_text, self.names[1]

        def broken(path, text, *more):
            if path.name == "catalog.json":
                raise KeyboardInterrupt
            if path.name == lost and text is not None:
                raise PermissionError(1, "Operation not permitted", str(path))
            real(path, text, *more)

        with mock.patch.object(tps, "write_text", broken):
            output = self.expect(2, "refresh", "--from", self.base, "--yes", text=(
                f"Interrumpido. No se pudo dejar como estaba: .claude/third-party-skills/reviews/{lost}\n"))
        self.assertNotIn("quedó como antes", output)

    def test_one_that_cannot_be_put_back_does_not_drag_the_rest(self):
        """De solo lectura, dañado o convertido en un enlace: solo se pierde el que falla."""
        self.evolve()
        lost, real, write = self.names[-1], os.replace, tps.write_text
        path, other = self.reviews / lost, self.temporary / "ajeno.md"
        other.write_text("ajeno")
        for name in self.names:
            (self.reviews / name).chmod(0o444)
        before = self.snapshot()
        before.pop(f".claude/third-party-skills/reviews/{lost}")

        def move(source, target):
            if Path(target).name in (lost, "catalog.json"):
                raise PermissionError(1, "Operation not permitted", str(target))
            real(source, target)

        def link(target, text, *more):
            if target.name == "catalog.json":
                path.symlink_to(other)
                raise PermissionError(1, "Operation not permitted", str(target))
            write(target, text, *more)

        good = path.read_bytes()
        for name, patched in (("de solo lectura", mock.patch.object(os, "replace", move)),
                              ("enlace", mock.patch.object(tps, "write_text", link))):
            with self.subTest(name), patched:
                self.expect(2, "refresh", "--from", self.base, "--yes", text=(
                    f"No se pudo dejar como estaba: .claude/third-party-skills/reviews/{lost}\n"))
            after = self.snapshot()
            after.pop(f".claude/third-party-skills/reviews/{lost}", None)
            self.assertEqual(after, before)
            if path.is_symlink():
                path.unlink()
            path.write_bytes(good)
        self.assertEqual(other.read_text(), "ajeno")

    def test_a_damaged_one_that_did_not_change_is_not_lost(self):
        path = self.reviews / self.names[0]
        path.write_bytes(b"\xf3")
        before = self.snapshot()
        with self.failing(path.name):
            output = self.expect(2, "refresh", "--from", self.base, "--yes")
        self.assertNotIn("No se pudo dejar como estaba", output)
        self.assertEqual(self.snapshot(), before)

    def test_says_what_it_could_not_put_back(self):
        self.evolve()
        before, real, lost = self.snapshot(), tps.write_text, self.names[1]

        def broken(path, text, *more):
            if path.name == "catalog.json" or path.name == lost and text is not None:
                raise PermissionError(1, "Operation not permitted", str(path))
            real(path, text, *more)

        with mock.patch.object(tps, "write_text", broken):
            self.expect(2, "refresh", "--from", self.base, "--yes", text=(
                f"No se pudo dejar como estaba: .claude/third-party-skills/reviews/{lost}\n", "catalog.json"))
        before.pop(f".claude/third-party-skills/reviews/{lost}")
        self.assertEqual(self.snapshot(), before)

    def test_a_link_placed_while_asking_is_not_followed(self):
        other = self.temporary / "ajena"
        shutil.copytree(self.reviews, other)

        def swap():
            shutil.rmtree(self.reviews)
            self.reviews.symlink_to(other)

        self.while_asking(swap, 2, "refresh", "--from", self.base, text="es un enlace")
        self.assertEqual(sorted(path.name for path in other.iterdir()), self.names)

    def test_what_changes_while_asking_is_not_lost(self):
        path = self.reviews / self.names[0]
        for name, change in (("cambia", lambda: path.write_text("mío")), ("desaparece", path.unlink)):
            with self.subTest(name):
                before = self.rest()
                self.while_asking(change, 2, "refresh", "--from", self.base, text="cambió")
                self.assertEqual(path.read_text() if path.exists() else None, "mío" if name == "cambia" else None)
                self.assertEqual([each for each in self.left() if each != path.name], self.names[1:])
                self.assertEqual(self.rest(), before)
                shutil.copy(self.base / ".claude/third-party-skills/reviews" / path.name, path)

    def test_a_copy_that_does_not_match_is_removed_too(self):
        """El catálogo está sano: se compara igual, y `refresh` deja el proyecto conforme."""
        path, damaged = self.reviews / f"alpha-{self.new[:7]}.md", self.reviews / f"beta-{self.new[:7]}.md"
        path.write_text(path.read_text().replace(self.new, "0" * 40))
        self.unchanged(1, "validate")
        damaged.write_bytes(damaged.read_bytes() + b"\xf3")
        self.unchanged(1, "validate", text="no está en UTF-8")
        marks = self.marked(self.unchanged(3, "refresh", "--from", self.base, text="El catálogo no cambia"))
        for name in (path.stem, damaged.stem):
            self.assertIn("distinto al de la base", marks[name])
        self.expect(0, "refresh", "--from", self.base, "--yes")
        self.assertEqual(self.left(), [])
        self.unchanged(0, "validate")

    def test_with_a_broken_catalog_only_the_base_counts(self):
        forgotten = f"alpha-{self.old[:7]}.md"
        self.incoming["skills"][0]["versions"].pop()
        (self.publish() / "reviews" / forgotten).unlink()
        self.catalog["skills"][1]["versions"][0].pop("approved")
        self.save()
        output = self.unchanged(3, "refresh", "--from", self.base, text="no se puede comparar")
        self.assertEqual(sorted(self.marked(output)), [name[:-3] for name in self.names if name != forgotten])
        self.expect(0, "refresh", "--from", self.base, "--yes")
        self.assertEqual(self.left(), [forgotten])

    def test_rejects_a_base_without_its_reviews(self):
        """Como otro proyecto: sin ellos no hay contra qué comprobar el catálogo."""
        shutil.rmtree(self.base / ".claude/third-party-skills/reviews")
        self.incoming["updated"] = "2027-01-15"
        (self.base / ".claude/third-party-skills/catalog.json").write_text(json.dumps(self.incoming))
        self.unchanged(1, "refresh", "--from", self.base, "--yes", text=("No se cambió nada", *self.names))

    def test_never_deletes_other_files(self):
        """Ni los que nombra un catálogo alterado, ni los que están detrás de un enlace."""
        outside = self.temporary / "ajeno.md"
        outside.write_text("mío")
        good, copies = copy.deepcopy(self.catalog), self.temporary / "copies"
        self.reviews.rename(copies)
        for target in ("selection.json", "../settings.json", str(outside)):
            for index, place in ((0, "disponible"), (2, "excluida")):
                bad = copy.deepcopy(good)
                bad["skills"][index].setdefault("excluded", {})["review"] = target
                for name, local, incoming in (("en la base", good, bad), ("en el proyecto", bad, good)):
                    with self.subTest(target=target, place=place, name=name):
                        shutil.rmtree(self.reviews, ignore_errors=True)
                        shutil.copytree(copies, self.reviews)
                        self.save(local)
                        self.incoming = {**incoming, "updated": "2027-01-15"}
                        self.publish()
                        before = self.rest("catalog.json")
                        self.run_script("refresh", "--from", self.base, "--yes")
                        self.assertEqual((self.rest("catalog.json"), outside.read_text()), (before, "mío"))
        self.save(good)
        self.incoming = good
        shutil.rmtree(self.reviews, ignore_errors=True)
        shutil.copytree(copies, self.reviews)
        self.publish()
        (self.reviews / self.names[0]).unlink()
        (self.reviews / self.names[0]).symlink_to(copies / self.names[0])
        self.unchanged(1, "refresh", "--from", self.base, "--yes", text="es un enlace")
        shutil.rmtree(self.reviews)
        self.reviews.symlink_to(copies)
        self.expect(2, "refresh", "--from", self.base, "--yes", text="es un enlace")
        self.assertEqual(sorted(path.name for path in copies.iterdir()), self.names)


class Kept(Project):
    """La base exige el análisis de cada versión, esté vigente o no, y el de cada skill excluida."""

    def setUp(self):
        super().setUp()
        self.files = {"vigente": f"alpha-{self.new[:7]}.md", "anterior": f"alpha-{self.old[:7]}.md",
                      "de otra skill": f"beta-{self.new[:7]}.md", "retirada": "delta-eeeeeee.md",
                      "excluida": "gamma-ddddddd.md"}
        self.unchanged(0, "validate", text="es la base")

    def rejected(self, *expected):
        """`validate` nombra cada incumplimiento, y ningún comando instala con ese catálogo."""
        output = self.unchanged(1, "validate", text=("es la base", *expected))
        self.assertEqual(output.splitlines()[-1], f"No conforme: {len(expected)} incumplimiento" + "s" * (len(expected) > 1))
        self.unchanged(1, "install", "beta", "--yes", text="validate")

    def test_every_review_is_required(self):
        reviews = self.state / "reviews"
        self.assertEqual(sorted(self.files.values()), sorted(path.name for path in reviews.iterdir()))
        for name, file in self.files.items():
            with self.subTest(name):
                content = (reviews / file).read_bytes()
                (reviews / file).unlink()
                self.rejected(f"reviews/{file}: no existe")
                (reviews / file).write_bytes(content)

    def test_losing_them_all_does_not_make_it_a_project(self):
        reviews = self.state / "reviews"
        missing = [f"reviews/{file}: no existe" for file in self.files.values()]
        for path in list(reviews.iterdir()):
            path.unlink()
        self.rejected(*missing)
        reviews.rmdir()
        self.rejected(*missing)

    def test_tests_that_cannot_be_read_do_not_make_it_a_project(self):
        """Como proyecto, `refresh` propondría borrar los análisis de la base."""
        tests = self.state / "tests"
        tests.chmod(0)
        try:
            for args in (("validate",), ("list",), ("refresh", "--from", self.project)):
                with self.subTest(args):
                    code, output = self.run_script(*args)
                    self.assertEqual(code, 2, output)
                    self.assertIn("Permission denied", output)
                    self.assertNotIn("es un proyecto", output)
        finally:
            tests.chmod(0o755)

    def test_every_review_must_match_its_version(self):
        changes = {
            "Skill": lambda text, version: text.replace("- **Skill**: ", "- **Skill**: otra-"),
            "Commit": lambda text, version: text.replace(f"**: {version['commit']}", "**: " + "0" * 40),
            "Huella": lambda text, version: text.replace(version["fingerprint"], "0" * 64),
            "H1": lambda text, version: text.replace("| Media |", "| Grave |"),
        }
        versions = {version["review"]: version for skill in self.catalog["skills"] for version in skill["versions"]}
        for name, file in self.files.items():
            path, version = self.state / "reviews" / file, versions.get(f"reviews/{file}")
            for label, change in changes.items():
                # Sin versión no hay commit, huella ni riesgos que comparar. Una retirada no se instala.
                if label != "Skill" and (not version or label == "H1" and version["status"] == "retired"):
                    continue
                with self.subTest(name, change=label):
                    content = path.read_text()
                    path.write_text(change(content, version))
                    self.assertNotEqual(path.read_text(), content)
                    self.rejected(f"reviews/{file}: {label} ")
                    path.write_text(content)


class Adopted(Project):
    """Un proyecto que usa la base: sin sus pruebas ni sus análisis, que quedan en self.base."""

    def setUp(self):
        super().setUp()
        self.base = self.temporary / "base/.claude/third-party-skills"
        self.base.mkdir(parents=True)
        shutil.copy(self.state / "catalog.json", self.base)
        (self.state / "reviews").rename(self.base / "reviews")
        shutil.rmtree(self.state / "tests")


class Offline(Adopted):
    """Lo que hace un proyecto sin consultar la base."""

    REVIEWS = 5  # dos versiones de alpha, una de beta, una de delta y la exclusión de gamma

    def setUp(self):
        super().setUp()
        self.selection({"alpha": self.new, "beta": self.new})
        self.expect(0, "install", "--from", self.temporary / "base", "--yes")
        self.patch("git", mock.Mock(side_effect=AssertionError("no debe usar la red")))

    def keep(self, *names):
        """Deja en el proyecto algunos análisis, como los tiene una copia anterior."""
        (self.state / "reviews").mkdir(exist_ok=True)
        for name in names:
            shutil.copy(self.base / "reviews" / name, self.state / "reviews")

    def test_works_without_reviews_or_network(self):
        for args in (("list",), ("verify",), ("validate",), *(("show", skill["name"]) for skill in self.catalog["skills"])):
            with self.subTest(args):
                self.unchanged(0, *args)
        self.expect(0, "remove", "alpha", "--yes")
        self.assertEqual(self.selection(), {"beta": self.new})

    def test_an_empty_tests_folder_does_not_make_it_the_base(self):
        """Git deja la carpeta si dentro quedó algo que ignora, como __pycache__."""
        (self.state / "tests/__pycache__").mkdir(parents=True)
        self.unchanged(0, "validate", text="es un proyecto")
        self.unchanged(0, "list")

    def test_validate_says_what_it_did_not_check(self):
        place = "https://github.com/acme/base/tree/main/.claude/third-party-skills/reviews"
        output = self.unchanged(0, "validate", text=("es un proyecto", f"Sin comprobar: {self.REVIEWS} análisis", place))
        self.assertEqual(output.splitlines()[-1], "Conforme: 4 skills")
        self.keep(f"alpha-{self.old[:7]}.md", "gamma-ddddddd.md")
        self.unchanged(0, "validate", text=("es un proyecto", f"Sin comprobar: {self.REVIEWS - 2} análisis", place))
        self.keep(*(path.name for path in (self.base / "reviews").iterdir()))
        self.assertNotIn("Sin comprobar", self.unchanged(0, "validate", text="es un proyecto"))

    def test_show_links_every_review(self):
        """También los de una versión anterior, una retirada y una excluida, con la dirección que da el catálogo."""
        alpha, beta, gamma, delta = self.catalog["skills"]
        for repository, ref in (("https://github.com/acme/base", "main"), ("https://github.com/otra/copia", "v2/estable")):
            self.catalog["source"] = {"repository": repository, "ref": ref}
            self.save()
            for name, entries in (("alpha", alpha["versions"]), ("beta", beta["versions"]),
                                  ("gamma", [gamma["excluded"]]), ("delta", delta["versions"])):
                with self.subTest(name, repository=repository):
                    lines = self.unchanged(0, "show", name).splitlines()
                    links = [line.strip() for line in lines if "/reviews/" in line]
                    self.assertEqual(links, [
                        f"Análisis: {repository}/blob/{ref}/.claude/third-party-skills/{entry['review']}" for entry in entries])
        lines = self.unchanged(0, "show", "alpha").splitlines()
        [older] = [index for index, line in enumerate(lines) if self.old in line and line.startswith("Otra versión")]
        self.assertIn(alpha["versions"][1]["review"], lines[older + 1])

    def test_a_review_that_is_there_must_match(self):
        """El de una versión anterior y el de una excluida también cuentan."""
        for name, old, new in ((f"alpha-{self.new[:7]}.md", self.new, "0" * 40),
                               (f"alpha-{self.old[:7]}.md", "Media", "Grave"),
                               ("gamma-ddddddd.md", "**Skill**: gamma", "**Skill**: otra")):
            with self.subTest(name):
                self.keep(name)
                path = self.state / "reviews" / name
                path.write_text(path.read_text().replace(old, new))
                output = self.unchanged(1, "validate", text=(
                    f"reviews/{name}", "es un proyecto", f"Sin comprobar: {self.REVIEWS - 1} análisis"))
                self.assertEqual(output.splitlines()[-1], "No conforme: 1 incumplimiento")
                for args in (("list",), ("show", "beta"), ("verify",), ("install", "--yes"), ("update", "--yes")):
                    self.unchanged(1, *args, text=("El catálogo tiene 1 incumplimiento.", "validate"))
                path.unlink()

    def test_a_review_that_cannot_be_read_is_not_absent(self):
        path = self.state / "reviews" / f"alpha-{self.new[:7]}.md"
        path.parent.mkdir()
        path.symlink_to("no-existe")
        self.unchanged(1, "validate", text="es un enlace")
        path.unlink()
        path.mkdir()
        self.unchanged(1, "validate", text="no es un archivo común")

    def test_everything_else_in_the_catalog_is_still_checked(self):
        """Sin análisis no se relaja ninguna otra regla, ni la forma de sus rutas."""
        alpha, gamma = self.catalog["skills"][0], self.catalog["skills"][2]
        for name, place, value, text in (
            ("commit", alpha["versions"][0], {"commit": "abc"}, "commit"),
            ("ruta de otra versión", alpha["versions"][0], {"review": alpha["versions"][1]["review"]}, "review"),
            ("ruta de una excluida", gamma["excluded"], {"review": "../../settings.json"}, "ruta de análisis"),
            ("sin aprobar", alpha["versions"][1], {"approved": ""}, "approved"),
            ("dirección de la base", self.catalog, {"source": {}}, "source.repository"),
        ):
            with self.subTest(name):
                before = dict(place)
                place.update(value)
                self.save()
                output = self.unchanged(1, "validate", text=(text, "es un proyecto"))
                self.assertIn("No conforme", output.splitlines()[-1])
                place.clear()
                place.update(before)

    def test_the_base_is_known_by_its_tests(self):
        """Si alguien las borra en la base, `validate` lo delata: dice que aplicó la otra regla."""
        self.assertNotIn("es la base", self.unchanged(0, "validate"))
        (self.state / "tests").mkdir()
        (self.state / "tests/test_x.py").touch()
        output = self.unchanged(1, "validate", text=("es la base", *(
            f"reviews/{path.name}: no existe" for path in (self.base / "reviews").iterdir())))
        self.assertEqual(output.splitlines()[-1], f"No conforme: {self.REVIEWS} incumplimientos")
        for args in (("list",), ("show", "beta"), ("verify",), ("install", "--yes"), ("update", "--yes")):
            self.unchanged(1, *args, text="validate")
        self.keep(*(path.name for path in (self.base / "reviews").iterdir()))
        output = self.unchanged(0, "validate", text=("es la base", "un análisis por versión"))
        self.assertEqual(output.splitlines()[-1], "Conforme: 4 skills")
        self.assertNotIn("Sin comprobar", output)


class Compared(Adopted):
    """Un proyecto compara su catálogo con el de la base antes de instalar o actualizar."""

    BASE = "https://github.com/acme/base"

    def setUp(self):
        super().setUp()
        self.clone = self.temporary / "base"
        self.remote = Origin(self.temporary / "remote")
        self.reachable, self.visits, read = True, [], tps.read_base

        def address(repository):
            if repository != self.BASE:
                return self.origin.folder.as_uri()
            return self.remote.folder.as_uri() if self.reachable else "file:///no-existe"

        def visit(source):
            self.visits.append(source)
            return read(source)

        self.patch("clone_url", address)
        self.patch("read_base", visit)
        self.publish()

    def publish(self, catalog=None):
        """Publica en la base ese catálogo. El del proyecto no cambia."""
        if catalog:
            (self.base / "catalog.json").write_text(json.dumps(catalog))
        shutil.rmtree(self.remote.folder / ".claude", ignore_errors=True)
        shutil.copytree(self.clone / ".claude", self.remote.folder / ".claude")
        self.commit = self.remote.commit()

    def in_base(self, action, *args, **changes):
        """Escribe un análisis en la base y no en el proyecto."""
        with mock.patch.object(self, "state", self.base):
            return action(*args, **changes)

    def agree(self):
        """La base y el proyecto quedan con el catálogo de la prueba."""
        self.save()
        self.publish(self.catalog)

    # --- Qué cuenta como distinto ---

    def test_an_intact_catalog_installs(self):
        output = self.unchanged(3, "install", "alpha", text=("comparado con la base", self.BASE, self.commit[:7]))
        self.assertLess(output.index(self.commit[:7]), output.index("alpha v2:"))
        self.assertEqual(self.visits, [None])
        self.expect(0, "install", "alpha", "beta", "--yes")
        self.assertEqual(self.visits, [None, None])  # una por comando, no una por skill
        self.assertEqual(self.selection(), {"alpha": self.new, "beta": self.new})
        self.assertFalse((self.state / "reviews").exists())

    def test_any_changed_entry_stops_everything(self):
        """También si la ficha alterada no es de la skill que se pide."""
        self.in_base(self.review, "alpha", self.new, [("H1", "Media"), ("H2", "Grave")],
                     fingerprint=self.catalog["skills"][0]["versions"][0]["fingerprint"])
        risk = {"finding": "H2", "reason": "Motivo", "date": "2026-12-27"}
        self.catalog["skills"][0]["versions"][0]["accepted_risks"] = [risk]
        self.in_base(self.review, "alpha", "8" * 40)  # un análisis sin aprobar: ninguna ficha de la base lo cita
        self.agree()
        self.expect(3, "install", "alpha", text="H2: Motivo")
        good = copy.deepcopy(self.catalog)
        new, old = (lambda c: c["skills"][0]["versions"][0]), (lambda c: c["skills"][0]["versions"][1])
        moved = lambda commit: {"commit": commit, "review": f"reviews/alpha-{commit[:7]}.md"}
        cases = {
            "commit": (lambda c: new(c).update(moved("7" * 40)), "alpha 7777777"),
            "resto del commit": (lambda c: new(c).update(commit=self.new[:7] + "0" * 33), f"alpha {self.new[:7]}"),
            "huella": (lambda c: new(c).update(fingerprint="0" * 64), f"alpha-{self.new[:7]}.md: Huella"),
            "huella de una versión anterior": (
                lambda c: old(c).update(fingerprint="0" * 64), f"alpha-{self.old[:7]}.md: Huella"),
            "análisis sin aprobar en la base": (
                lambda c: new(c).update(moved("8" * 40), fingerprint=sha("alpha" + "8" * 40), accepted_risks=[]),
                "alpha 8888888"),
            "hallazgo aceptado que falta": (lambda c: new(c).update(accepted_risks=[]), "H2 es grave"),
            "hallazgo aceptado que sobra": (
                lambda c: new(c)["accepted_risks"].append({**risk, "finding": "H1"}), "alpha: acepta H1"),
            "skill que la base no tiene": (
                lambda c: c["skills"].append(self.skill("omega", [self.version("omega", "9" * 40)])), "omega 9999999"),
        }
        for name, (change, text) in cases.items():
            self.catalog = copy.deepcopy(good)
            change(self.catalog)
            self.save()
            self.expect(0, "validate")  # sin la base, nada lo delata
            for asked in ("alpha", "beta"):
                with self.subTest(name, asked=asked):
                    self.unchanged(1, "install", asked, "--yes", text=(
                        "no coincide con la base", self.BASE, text, "No se instaló nada", "refresh"))
        self.catalog = good
        self.save()
        self.expect(0, "install", "alpha", "beta", "--yes")

    def test_what_the_base_may_change_without_stopping_a_project(self):
        """Una versión más nueva, una skill nueva, otros textos, o una que este proyecto tiene excluida."""
        base = copy.deepcopy(self.catalog)
        alpha = base["skills"][0]
        alpha.update(purpose="Otro texto", notes=["Aviso nuevo"])
        alpha["versions"][0]["status"] = "previous"
        alpha["versions"].insert(0, self.version("alpha", "8" * 40, label="v3"))
        base["skills"][2] = self.skill("gamma", [self.version("gamma", "6" * 40)])
        base["skills"].append(self.skill("omega", [self.version("omega", "9" * 40)]))
        for name, commit in (("alpha", "8" * 40), ("gamma", "6" * 40), ("omega", "9" * 40)):
            self.in_base(self.review, name, commit)
        self.publish(base)
        self.expect(0, "install", "alpha", "--yes", text="instalada, v2")
        self.assertEqual(self.selection(), {"alpha": self.new})

    def test_a_corrected_review_asks_for_the_new_catalog(self):
        """Nadie alteró la ficha: la base encontró después un hallazgo grave, y lo aceptó."""
        base = copy.deepcopy(self.catalog)
        version = base["skills"][0]["versions"][0]
        version["accepted_risks"] = [{"finding": "H2", "reason": "Motivo", "date": "2026-12-28"}]
        self.in_base(self.review, "alpha", self.new, [("H2", "Grave")], fingerprint=version["fingerprint"])
        self.publish(base)
        self.unchanged(1, "install", "beta", "--yes", text=("H2 es grave", "refresh"))
        self.expect(0, "refresh", "--yes")
        self.expect(0, "install", "beta", "--yes")

    # --- Con qué copia de la base ---

    def test_an_unreachable_base_changes_nothing(self):
        self.reachable = False
        output = self.unchanged(2, "install", "alpha", "--yes", text=(self.BASE, "No se instaló nada", "--from"))
        self.assertNotIn("no coincide", output)
        self.expect(0, "install", "alpha", "--from", self.clone, "--yes", text=str(self.clone))
        self.assertEqual(self.visits, [None, str(self.clone)])
        self.catalog["skills"][1]["versions"][0]["fingerprint"] = "0" * 64
        self.save()
        self.unchanged(1, "install", "beta", "--from", self.clone, "--yes", text=("Huella", str(self.clone)))

    def test_another_address_of_the_base(self):
        other = "https://github.com/otra/base"
        self.catalog["source"]["repository"] = other
        self.save()
        address = tps.clone_url
        self.patch("clone_url", lambda repository: "file:///no-existe" if repository == other else address(repository))
        self.unchanged(2, "install", "alpha", "--yes", text=other)
        self.expect(0, "install", "alpha", "--from", self.BASE, "--yes", text=(self.BASE, self.commit[:7]))
        self.assertEqual(json.loads((self.state / "catalog.json").read_text())["source"]["repository"], other)

    def test_a_copy_in_the_personal_folder(self):
        """Escrito `--from=~/base`, la terminal no cambia la ~."""
        self.reachable = False
        with mock.patch.dict(os.environ, {"HOME": str(self.temporary)}):
            self.unchanged(3, "install", "alpha", "--from=~/base", text="comparado con la base")

    def test_only_a_valid_copy_of_the_base_counts(self):
        empty = self.temporary / "empty"
        empty.mkdir()
        for source in (empty, "https://github.com/a/b/c", "otra", "~nadie-con-este-nombre/base"):
            with self.subTest(source):
                self.unchanged(2, "install", "alpha", "--from", source, "--yes", text="no es una copia de la base")
        self.selection({"alpha": self.old})
        for command in ("install", "update", "refresh"):  # como con una variable sin definir
            with self.subTest(command):
                self.unchanged(2, command, "--from", "", "--yes", text="--from")
        self.assertNotIn("", self.visits)
        (self.state / "selection.json").unlink()
        # Un proyecto sin análisis, como este, no puede hacer de base.
        self.unchanged(1, "install", "alpha", "--from", self.project, "--yes", text=(
            f"reviews/alpha-{self.new[:7]}.md: no existe", "No se instaló nada"))
        broken = copy.deepcopy(self.catalog)
        broken["skills"][3]["versions"][0].pop("approved")
        self.publish(broken)
        self.unchanged(1, "install", "alpha", "--yes", text=("delta.versions[0].approved: falta", "--from"))

    def test_a_base_that_cannot_be_read(self):
        with mock.patch.object(tps, "receive_base", side_effect=PermissionError(13, "Permission denied", "x.md")):
            self.unchanged(2, "install", "alpha", "--yes", text=("Permission denied", "No se instaló nada", "--from"))

    def test_the_base_is_read_only_when_something_changes(self):
        self.expect(0, "install", "alpha", "beta", "--yes")
        self.visits.clear()
        self.reachable = False
        for args in (("install",), ("install", "alpha"), ("update",), ("list",), ("show", "alpha"), ("verify",),
                     ("validate",)):
            self.unchanged(0, *args)
        self.expect(0, "remove", "beta", "--yes")
        (self.state / "selection.json").unlink()
        self.expect(0, "install", "alpha", "--yes", text="agregada a la selección")
        personal = self.config / "skills/beta/SKILL.md"
        personal.parent.mkdir(parents=True)
        personal.write_text("---\nname: beta\n---\n")
        self.expect(0, "install", "beta", "--yes", text="Se omite en esta máquina")
        self.assertEqual(self.visits, [])
        self.unchanged(2, "install", "beta", "--include-duplicates", "--yes", text=self.BASE)

    # --- Lo que la base retiró ---

    def retire(self, version, **changes):
        version.update(status="retired", retired={"date": "2027-01-10", "reason": "Filtraba datos"}, **changes)

    def test_retired_or_excluded_only_in_the_base(self):
        """Esa no se instala y las demás siguen. Un hallazgo grave que explica el retiro no es una alteración."""
        retired, excluded = copy.deepcopy(self.catalog), copy.deepcopy(self.catalog)
        version = retired["skills"][0]["versions"][0]
        self.retire(version)
        excluded["skills"][0].update(versions=[], status="excluded", excluded={
            "reason": "Filtraba datos", "date": "2027-01-10", "review": f"reviews/alpha-{self.new[:7]}.md"})
        self.in_base(self.review, "alpha", self.new, [("H7", "Grave")], fingerprint=version["fingerprint"])
        for name, base, state in (("retirada", retired, "retiró la versión v2"), ("excluida", excluded, "excluyó")):
            with self.subTest(name):
                self.publish(base)
                output = self.expect(1, "install", "alpha", "beta", "--yes", text=(
                    state, "10-01-2027", "Filtraba datos", "refresh", "beta: instalada"))
                self.assertNotIn("alpha v2:", output)
                self.assertFalse(self.installed("alpha").exists())
                self.assertEqual(self.selection(), {"beta": self.new})
                self.unchanged(1, "install", "alpha", "--yes", text="Filtraba datos")
                self.reset({})
                for code, names in ((1, ("alpha", "beta")), (3, ("beta",))):
                    output = self.unchanged(code, "install", *names, text="Falta en tu selección: alpha. Hoy no se puede")
                    self.assertNotIn("Para sumarla", output)

    def test_what_a_skill_leans_on(self):
        """Solo avisa si falta, y solo propone instalar lo que se puede."""
        advice = "Falta en tu selección: alpha. Para sumarla: install alpha"
        self.unchanged(3, "install", "beta", text=advice)
        self.assertNotIn("Falta en tu", self.unchanged(3, "install", "alpha", "beta"))
        self.selection({"alpha": self.new})
        self.assertNotIn("Falta en tu", self.unchanged(3, "install", "beta"))
        self.selection({})
        self.catalog["skills"][1]["related"] = ["gamma", "alpha", "delta"]  # excluida, disponible y retirada
        self.agree()
        self.unchanged(3, "install", "beta", text=(
            advice, "Falta en tu selección: gamma, delta. Hoy no se puede instalar"))

    def test_a_retired_version_does_not_hide_a_changed_entry(self):
        base = copy.deepcopy(self.catalog)
        self.retire(base["skills"][0]["versions"][0])
        self.publish(base)
        self.catalog["skills"][0]["versions"][0]["fingerprint"] = "0" * 64
        self.save()
        self.unchanged(1, "install", "beta", "--yes", text=("no coincide con la base", "Huella"))

    def test_only_the_version_to_install_matters(self):
        base = copy.deepcopy(self.catalog)
        self.retire(base["skills"][0]["versions"][1])
        self.publish(base)
        self.expect(0, "install", "alpha", "--yes")
        self.reset({"alpha": self.old})
        self.unchanged(1, "install", "--yes", text=("retiró la versión v1", "Filtraba datos"))

    # --- update ---

    def test_update_compares_too(self):
        """Aunque no esté instalada en esta máquina: cambia la versión que instalará el resto del equipo."""
        self.selection({"alpha": self.old, "beta": self.new})
        self.expect(0, "install", "beta", "--yes")
        self.visits.clear()
        self.unchanged(3, "update", text=("alpha: v1 → v2", "comparado con la base", self.commit[:7]))
        self.assertEqual(self.visits, [None])
        fingerprint, version = self.catalog["skills"][1]["versions"][0]["fingerprint"], self.catalog["skills"][3]
        version["versions"][0]["fingerprint"] = "0" * 64
        self.save()
        self.unchanged(1, "update", "--yes", text=("no coincide con la base", "Huella", "No se instaló nada"))
        version["versions"][0]["fingerprint"] = sha("delta" + "e" * 40)
        self.save()
        self.reachable = False
        self.unchanged(2, "update", "--yes", text=(self.BASE, "--from"))
        self.expect(0, "update", "--from", self.clone, "--yes")
        self.assertEqual(self.selection(), {"alpha": self.new, "beta": self.new})
        # Reponer una modificada también descarga.
        (self.installed("beta") / "SKILL.md").write_text("mi cambio")
        self.unchanged(2, "update", "beta", "--discard-changes", "--yes", text=self.BASE)
        self.reachable = True
        self.expect(0, "update", "beta", "--discard-changes", "--yes")
        self.assertEqual(self.fingerprint("beta"), fingerprint)

    def test_plans_link_the_reviews(self):
        """Se pueden leer antes de confirmar. En el proyecto no hay ninguno, así que su ruta no serviría."""
        link = f"{self.BASE}/blob/main/.claude/third-party-skills/reviews/alpha-"
        self.unchanged(3, "install", "alpha", text=f"  Análisis: {link}{self.new[:7]}.md\n")
        self.selection({"alpha": self.old})
        change = f"  Análisis: {link}{self.old[:7]}.md → {link}{self.new[:7]}.md\n"
        self.unchanged(3, "update", text=change)
        versions = self.catalog["skills"][0]["versions"]
        versions[:] = [{**versions[1], "status": "current"}]  # el proyecto todavía no conoce la nueva
        self.save()
        self.unchanged(3, "refresh", text=("alpha v2: versión nueva", change))

    def two_versions_of_beta(self, **changes):
        beta = self.catalog["skills"][1]
        newest = self.in_base(self.real, "beta", self.old, label="v2",
                              license={"id": "Apache-2.0", "file": "LICENSE", "added": True}, **changes)
        beta["versions"][0].update(status="previous", settings={})
        beta["versions"].insert(0, newest)

    def test_update_skips_what_the_base_retired(self):
        self.two_versions_of_beta()
        self.agree()
        self.selection({"alpha": self.old, "beta": self.new})
        base = copy.deepcopy(self.catalog)
        self.retire(base["skills"][0]["versions"][0])
        self.publish(base)
        output = self.expect(1, "update", "--yes", text=("alpha: no se actualiza", "retiró la versión v2", "10-01-2027",
                                                         "Filtraba datos", "refresh", "beta: v1 → v2"))
        self.assertNotIn("alpha: v1", output)
        self.assertEqual(self.selection(), {"alpha": self.old, "beta": self.old})
        self.unchanged(1, "update", "--yes", text="Filtraba datos")

    def test_update_never_splits_a_group(self):
        self.two_versions_of_beta(settings={"SHARED": "2"})
        self.catalog["skills"][0]["versions"][0]["settings"] = {"SHARED": "2"}
        self.settings["env"] = {"SHARED": "2"}
        self.agree()
        self.selection({"alpha": self.old, "beta": self.new})
        self.expect(3, "update", text="juntas")
        base = copy.deepcopy(self.catalog)
        self.retire(base["skills"][0]["versions"][0])
        self.publish(base)
        self.unchanged(1, "update", "beta", "--yes", text=(
            "alpha: no se actualiza", "Filtraba datos", "beta: no se actualiza", "comparte una variable con alpha"))

    # --- En la base ---

    def test_the_base_uses_its_own_reviews(self):
        (self.state / "tests").mkdir()
        (self.state / "tests/test_x.py").touch()
        shutil.copytree(self.base / "reviews", self.state / "reviews")
        self.reachable = False
        self.expect(0, "install", "alpha", "--yes", text="esta copia")
        self.assertEqual(self.visits, [])
        other = copy.deepcopy(self.catalog)
        self.retire(other["skills"][1]["versions"][0])
        self.publish(other)
        self.unchanged(1, "install", "beta", "--from", self.clone, "--yes", text="Filtraba datos")


if __name__ == "__main__":
    unittest.main()
