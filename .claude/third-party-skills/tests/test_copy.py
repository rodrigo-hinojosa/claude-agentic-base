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
        cls.env = {**clean, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        objects = ROOT / cls.git("rev-parse", "--git-path", "objects").decode().strip()
        (Path(folder.name) / "objects").mkdir()
        cls.env.update(GIT_INDEX_FILE=f"{folder.name}/index", GIT_OBJECT_DIRECTORY=f"{folder.name}/objects",
                       GIT_ALTERNATE_OBJECT_DIRECTORIES=str(objects))
        cls.git("add", "--all", ".")
        cls.tree = cls.git("write-tree").decode().strip()

    @classmethod
    def git(cls, *args):
        return subprocess.run(["git", *args], cwd=ROOT, env=cls.env, stdout=subprocess.PIPE, check=True).stdout

    def archive(self, paths):
        """{archivo: contenido} de la copia inicial."""
        with tarfile.open(fileobj=io.BytesIO(self.git("archive", self.tree, *paths))) as copied:
            return {member.name: copied.extractfile(member).read() for member in copied if member.isfile()}

    def merge(self, paths):
        """Los archivos que puede tocar una fusión, sea cual sea la versión desde la que parte."""
        return self.git("ls-files", "-z", "--", *paths).decode().split("\0")[:-1]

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
        [paths] = [paths for kind, paths in documented().values() if kind is COPY]
        self.assertEqual(self.archive(paths)[CATALOG], (ROOT / CATALOG).read_bytes())


if __name__ == "__main__":
    unittest.main()
