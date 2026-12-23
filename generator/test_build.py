#!/usr/bin/env python3
"""Portability and orchestration tests; no rendering dependencies required."""

import ast
import contextlib
import io
import os
from pathlib import Path
import sys
import unittest
from unittest import mock

import build
import build_paths


class BuildPortabilityTests(unittest.TestCase):
    def test_paths_are_derived_from_the_checkout(self):
        self.assertEqual(build_paths.GENERATOR, Path(build_paths.__file__).resolve().parent)
        self.assertEqual(build_paths.ROOT, build_paths.GENERATOR.parent)
        self.assertEqual(build_paths.OUT_PATH, build_paths.GENERATOR / "out")
        self.assertEqual(build_paths.FONTS_PATH, build_paths.ROOT / "fonts")
        self.assertEqual(build_paths.PROJECT_PATH, build_paths.ROOT / "canvas" / "project")
        self.assertTrue(build_paths.OUT.endswith(os.sep))
        self.assertTrue(build_paths.FONTDIR.endswith(os.sep))

    def test_generator_has_no_workspace_absolute_paths_and_parses(self):
        forbidden = ("/home/" + "claude", "/tmp/" + "claude-", "/" + "Users/")
        for path in build_paths.GENERATOR.glob("*.py"):
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertFalse(any(value in text for value in forbidden))
                ast.parse(text, filename=str(path))

    def test_pdf_lookups_keep_complete_generator_filenames(self):
        text = (build_paths.GENERATOR / "pdfbuild.py").read_text(encoding="utf-8")
        self.assertIn('GRIM + "gen_html_b.py"', text)
        self.assertIn('GRIM + "gen_html_c.py"', text)

    def test_default_dry_run_builds_etext_then_pdf(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            build.run_commands("pdf", dry_run=True)
        lines = output.getvalue().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("generator/build_etext.py", lines[0])
        self.assertIn("generator/make_pdf.py", lines[1])

    def test_all_stage_includes_legacy_plates_text_and_pdf_in_order(self):
        commands = build.commands_for("all")
        self.assertEqual(commands[0], ("page1.py",))
        self.assertIn(("build_v2.py", "slips"), commands)
        self.assertIn(("build_text.py",), commands)
        self.assertEqual(commands[-2:], (("build_etext.py",), ("make_pdf.py",)))

    def test_runner_uses_checkout_cwd_and_deterministic_environment(self):
        calls = []

        def fake_runner(argv, **kwargs):
            calls.append((argv, kwargs))
            return "ok"

        with mock.patch.object(build, "ensure_directories"), \
             mock.patch.object(build, "require_sources"), \
             mock.patch.object(build, "check_dependencies"):
            results = build.run_commands("etext", runner=fake_runner)
        self.assertEqual(results, ["ok"])
        argv, kwargs = calls[0]
        self.assertEqual(argv[0], sys.executable)
        self.assertEqual(Path(argv[1]), build_paths.GENERATOR / "build_etext.py")
        self.assertEqual(kwargs["cwd"], build_paths.ROOT)
        self.assertEqual(kwargs["env"]["PYTHONHASHSEED"], "0")
        self.assertEqual(kwargs["env"]["PYTHONPATH"].split(os.pathsep)[0], str(build_paths.GENERATOR))
        self.assertTrue(kwargs["check"])

    def test_missing_dependencies_are_actionable(self):
        with mock.patch.object(build.importlib.util, "find_spec", return_value=None), \
             mock.patch.object(build.shutil, "which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "PIL.*qpdf"):
                build.check_dependencies("pdf")


if __name__ == "__main__":
    unittest.main()
