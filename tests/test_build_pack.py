"""Check source-reference integrity and keep solutions out of learner PDFs."""

import copy
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_pack", ROOT / "scripts/build_pack.py")
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


class StudyPackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = builder.load_pack(ROOT / "papers/uniskill/pack.json")

    def test_rejects_ungradeable_or_untraceable_questions(self):
        mutations = [
            ("duplicate ID", lambda p: p["questions"][1].update(id="Q01")),
            ("unknown source", lambda p: p["questions"][0]["source_refs"][0].update(source="missing")),
            ("incomplete rubric", lambda p: p["questions"][0].update(checkpoints=["only one"])),
            ("incomplete hints", lambda p: p["questions"][0].update(hints=[])),
            ("unsafe output slug", lambda p: p.update(slug="../../other")),
            ("ambiguous book mode", lambda p: p["questions"][0].update(mode="maybe")),
            ("malformed question", lambda p: p["questions"].__setitem__(0, None)),
        ]
        for label, mutate in mutations:
            with self.subTest(label=label):
                pack = copy.deepcopy(self.pack)
                mutate(pack)
                with self.assertRaises(builder.PackError):
                    builder.validate_pack(pack)

    def test_pdfs_include_all_questions_and_separate_answers(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = builder.build_pdfs(self.pack, tmp)
            workbook = PdfReader(files[0])
            guide = PdfReader(files[1])
            learner_text = "\n".join(page.extract_text() for page in workbook.pages)
            tutor_text = "\n".join(page.extract_text() for page in guide.pages)
            for question in self.pack["questions"]:
                needle = f"{question['id']} / {question['title']}"
                self.assertIn(needle, learner_text)
                self.assertIn(needle, tutor_text)
                # Unique answer, hint, and rubric phrases must remain tutor-only.
                for private in [question["solution"][0], *question["hints"], *question["checkpoints"]]:
                    normalized_private = " ".join(private.split())
                    self.assertNotIn(normalized_private, " ".join(learner_text.split()))
                    self.assertIn(normalized_private, " ".join(tutor_text.split()))
            self.assertIn("35.7%", tutor_text)
            self.assertNotIn("35.7%", learner_text)
            self.assertIn("95-minute", learner_text)
            self.assertIn("Live Q&A", learner_text)
            for reader in (workbook, guide):
                for page in reader.pages:
                    self.assertGreater(len(page.extract_text().strip()), 100)

    def test_learner_only_cli_does_not_write_answer_document(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/build_pack.py"),
                 str(ROOT / "papers/uniskill/pack.json"), "--audience", "learner", "--out", tmp],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual([p.name for p in Path(tmp).glob("*.pdf")], ["uniskill-workbook.pdf"])

    def test_compact_session_stays_short_and_keeps_answers_separate(self):
        pack = builder.load_pack(ROOT / "papers/uniskill-compact/pack.json")
        self.assertEqual(sum(q["minutes"] for q in pack["questions"]), 20)
        with tempfile.TemporaryDirectory() as tmp:
            files = builder.build_pdfs(pack, tmp)
            texts = []
            for file in files:
                reader = PdfReader(file)
                self.assertEqual(len(reader.pages), 2)
                text = "\n".join(page.extract_text() for page in reader.pages)
                texts.append(text)
                for q in pack["questions"]:
                    self.assertIn(q["id"] + " / " + q["title"], text)
                self.assertNotIn("Readiness and source map", text)
            self.assertNotIn("19.7%", texts[0])
            self.assertIn("19.7%", texts[1])


if __name__ == "__main__":
    unittest.main()
