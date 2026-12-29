"""Pruebas de lo que la base entrega a un proyecto, según los comandos del README. Sin red.

Miden los archivos actuales, también los que no tienen commit, y no escriben en el repositorio:
usan un índice y objetos temporales. Los comandos se leen del README, no se repiten aquí.
"""
import io
import os
import re
import shlex
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CATALOG = ".claude/third-party-skills/catalog.json"
SCRIPT = ".claude/scripts/third-party-skills.py"
ONLY_IN_THE_BASE = (".claude/third-party-skills/reviews/", ".claude/third-party-skills/tests/")
COPY = re.compile(r'git -C "\$BASE" archive HEAD (?P<paths>.+) \| tar -xf -')
MERGE = re.compile(r"git diff [0-9a-f]{7} FETCH_HEAD -- (?P<paths>.+) \| git apply --3way")
# Lo que pesaba la copia antes del catálogo: la suma de los archivos que entrega
# `git archive c30b88d .claude .specify .mcp.json .worktreeinclude`. Ese commit no cambia.
BASELINE, BASELINE_PATHS = 912_833, {".claude", ".specify", ".mcp.json", ".worktreeinclude"}
# Cuánto más puede pesar. Lo fijó una spec y solo otra puede cambiarlo.
LIMIT = 200_000


def documented():
    """Los comandos del README que llevan archivos de la base a un proyecto: {comando: (tipo, rutas)}."""
    found = {}
    for block in re.findall(r"^ *```bash\n(.*?)^ *```$", (ROOT / "README.md").read_text(encoding="utf-8"), re.M | re.S):
        for line in map(str.strip, block.splitlines()):
            for kind in (COPY, MERGE):
                match = kind.fullmatch(line)
                if match:
                    found[line] = kind, shlex.split(match["paths"])
            if line not in found and re.search(r"\barchive\b|\bapply\b", line):
                raise AssertionError(f"Esta prueba no reconoce un comando del README que copia la base: {line}")
    return found


class Copied(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        clean = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        # Los objetos del repositorio no se le muestran a Git: al reutilizarlos les cambia la fecha.
        cls.env = {**clean, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_INDEX_FILE": f"{folder.name}/index", "GIT_OBJECT_DIRECTORY": f"{folder.name}/objects"}
        (Path(folder.name) / "objects").mkdir()
        cls.git("add", "--all", ".")
        cls.tree = cls.git("write-tree").decode().strip()

    @classmethod
    def git(cls, *args, **more):
        return subprocess.run(["git", *args], cwd=ROOT, env=cls.env, stdout=subprocess.PIPE, check=True, **more).stdout

    def archive(self, paths, tree=None):
        """{archivo: contenido} de la copia inicial."""
        with tarfile.open(fileobj=io.BytesIO(self.git("archive", tree or self.tree, *paths))) as copied:
            return {member.name: copied.extractfile(member).read() for member in copied if member.isfile()}

    def merge(self, paths):
        """Los archivos que puede tocar una fusión, sea cual sea la versión desde la que parte."""
        return self.git("ls-files", "-z", "--", *paths).decode().split("\0")[:-1]

    def initial(self):
        """Las rutas de la copia inicial."""
        [paths] = [paths for kind, paths in documented().values() if kind is COPY]
        return paths

    def check_weight(self, tree):
        """Cuántos bytes agrega la copia de ese árbol. Falla si pasa el tope."""
        added = sum(map(len, self.archive(self.initial(), tree).values())) - BASELINE
        if added > LIMIT:
            sizes = "agrega {:,} bytes a un proyecto y el tope es {:,}".format(added, LIMIT).replace(",", ".")
            self.fail(f"La copia de la base {sizes}. Reduce otra parte de la copia: el tope lo cambia solo una spec, "
                      "y las versiones del catálogo no se borran.")
        return added

    def filled(self, size):
        """El árbol actual con un archivo más, de ese tamaño, dentro de la copia."""
        self.addCleanup(self.git, "read-tree", self.tree)
        blob = self.git("hash-object", "-w", "--stdin", input=bytes(size)).decode().strip()
        self.git("update-index", "--add", "--cacheinfo", f"100644,{blob},.claude/filler")
        return self.git("write-tree").decode().strip()

    def test_the_readme_has_every_route(self):
        kinds = [kind for kind, _ in documented().values()]
        self.assertEqual((kinds.count(COPY), kinds.count(MERGE)), (1, 3))

    def test_no_route_takes_what_stays_in_the_base(self):
        for command, (kind, paths) in documented().items():
            with self.subTest(command):
                names = list(self.archive(paths) if kind is COPY else self.merge(paths))
                self.assertIn(SCRIPT, names)
                extra = [name for name in names if name.startswith(ONLY_IN_THE_BASE)]
                if extra:
                    self.fail("\n".join((f"{command}\nlleva al proyecto lo que debe quedar en la base:", *extra)))

    def test_the_catalog_arrives_intact(self):
        self.assertEqual(self.archive(self.initial())[CATALOG], (ROOT / CATALOG).read_bytes())

    def test_the_copy_is_within_the_limit(self):
        self.assertEqual(set(self.initial()), BASELINE_PATHS, "La línea base se midió con otras rutas.")
        self.check_weight(self.tree)

    def test_an_excess_is_detected(self):
        room = LIMIT - self.check_weight(self.tree)
        self.assertEqual(self.check_weight(self.filled(room)), LIMIT)
        with self.assertRaisesRegex(AssertionError, r"agrega 201\.000 bytes .* el tope es 200\.000\b"):
            self.check_weight(self.filled(room + 1_000))


if __name__ == "__main__":
    unittest.main()
