"""Pruebas de third-party-skills.py, sin red.

    python3 -m unittest discover -s .claude/third-party-skills/tests -v

Los repositorios de origen son locales. La dirección y el protocolo se reemplazan
en memoria: el script no tiene ninguna opción para descargar desde otro sitio.
"""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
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
        self.origin = Origin(self.temporary / "origin")
        self.patch("ROOT", self.project)
        self.patch("PROTOCOL", "file")
        self.patch("clone_url", lambda repository: self.origin.folder.as_uri())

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
                raise tps.Stop("Git respondi\u00f3: could not read Username: terminal prompts disabled")
            return real(folder, *args, **options)

        self.patch("git", without_repository)
        with self.assertRaises(tps.Stop) as caught:
            self.files("0" * 40)
        self.assertIn("no existe o dej\u00f3 de ser p\u00fablico", str(caught.exception))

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
        self.expect(2, *self.args, "--output", busy, text="vac\u00eda")
        self.assertEqual([p.name for p in busy.iterdir()], ["propio"])
        targets = [self.project / ".claude/skills/alpha", self.project / "review",
                   self.temporary / ".Claude-otro/skills/alpha"]
        if (self.temporary / "PROJECT").exists():  # macOS no distingue may\u00fasculas
            targets.append(self.temporary / "PROJECT/review")
        for target in targets:
            self.expect(2, *self.args, "--output", target, text="fuera del proyecto")
            self.assertFalse(target.exists())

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
        # Como en GitHub: el commit de un fork se puede pedir por la direcci\u00f3n del original.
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


class Validate(Case):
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
            f"# An\u00e1lisis de seguridad: {name}\n\n- **Skill**: {name}\n- **Commit**: {commit}\n"
            f"- **Huella**: {fingerprint or sha(name + commit)}\n\n## Hallazgos\n\n"
            "| Id | Gravedad | D\u00f3nde | Qu\u00e9 permite | Control o decisi\u00f3n |\n"
            f"| --- | --- | --- | --- | --- |\n{rows}\n## Qu\u00e9 no se revis\u00f3\n\n| Otra | Grave |\n", encoding="utf-8")

    def save(self, catalog=None, settings=None):
        (self.state / "catalog.json").write_text(json.dumps(catalog or self.catalog), encoding="utf-8")
        (self.project / ".claude/settings.json").write_text(json.dumps(settings or self.settings))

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
            ("2 nombre inv\u00e1lido", lambda c: alpha(c).update(name="Alpha_1"), "Alpha_1.name"),
            ("2 nombre distinto de la carpeta", lambda c: first(c).update(path="skills/otra"), "carpeta"),
            ("3 directorio", lambda c: alpha(c).update(repository="https://skills.sh/a/b"), "repository"),
            ("3 con salto de l\u00ednea", lambda c: alpha(c).update(repository=REPOSITORY + "\n"), "repository"),
            ("4 commit corto", lambda c: first(c).update(commit="aaaaaaa"), "commit"),
            ("4 huella", lambda c: first(c).update(fingerprint="z" * 64), "fingerprint"),
            ("5 dos vigentes", lambda c: alpha(c)["versions"][1].update(status="current"), "vigente"),
            ("5 vigente al final", lambda c: alpha(c)["versions"].reverse(), "primera"),
            ("5 commit repetido", lambda c: alpha(c)["versions"].append(copy.deepcopy(first(c))), "repetido"),
            ("6 an\u00e1lisis ausente", lambda c: (self.state / first(c)["review"]).unlink(), "no existe"),
            ("6 an\u00e1lisis de otra versi\u00f3n",
             lambda c: first(c).update(review=alpha(c)["versions"][1]["review"]), "review"),
            ("6 otra huella", lambda c: self.review("alpha", self.ALPHA, fingerprint="0" * 64), "Huella"),
            ("7 sin aprobar", lambda c: first(c).pop("approved"), "approved"),
            ("7 fecha inv\u00e1lida", lambda c: first(c).update(approved="s\u00ed"), "approved"),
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
            ("9 comod\u00edn", lambda c: beta(c)["versions"][0]["downloads"][0].update(version="1.2.x"), "1.2.x"),
            ("9 rango de npm", lambda c: beta(c)["versions"][0]["downloads"][0].update(version="1.2"), "npm"),
            ("excluida con versiones", lambda c: alpha(c).update(
                status="excluded", excluded=c["skills"][2]["excluded"]), "excluida"),
            ("excluida sin motivo", lambda c: c["skills"][2].pop("excluded"), "excluded"),
            ("retirada sin motivo", lambda c: alpha(c)["versions"][1].update(status="retired"), "retired"),
            ("activaci\u00f3n desconocida", lambda c: alpha(c).update(activation="manual"), "activation"),
        ]
        for name, change, text in cases:
            with self.subTest(name):
                catalog = copy.deepcopy(self.catalog)
                self.review("alpha", self.ALPHA)
                change(catalog)
                self.save(catalog)
                self.expect(1, "validate", text=text)

    def test_rule_10_settings(self):
        for name, settings, text in (
            ("variable distinta", {**self.settings, "env": {"BETA_VERSION": "1.1.0"}}, "BETA_VERSION"),
            ("variable ausente", {**self.settings, "env": {}}, "BETA_VERSION"),
            ("l\u00edmite ausente", {**self.settings, "skillOverrides": {}}, "alpha"),
            ("l\u00edmite distinto", {**self.settings, "skillOverrides": {"alpha": "on"}}, "alpha"),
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
        for name, text in (("inv\u00e1lido", "{"), ("lista", "[]"), ("clave repetida", '{"schema": 1, "schema": 1}')):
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


if __name__ == "__main__":
    unittest.main()
