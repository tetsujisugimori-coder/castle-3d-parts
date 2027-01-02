from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import integration_preservation as guard


class IntegrationPreservationTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.repo = Path(scratch.name)
        self.git("init", "-q")
        for key, value in (
            ("user.name", "Stage 5C test"),
            ("user.email", "stage5c@example.invalid"),
            ("core.autocrlf", "false"),
        ):
            self.git("config", key, value)
        self.write("LOG.md", "existing log\n")
        self.write("cad/original.fcstd", "fixed CAD input")
        self.base = self.commit("old base")
        self.write("docs/later.md", "already integrated in main")
        self.main = self.commit("main")
        self.reset(self.base)
        self.write("LOG.md", "existing log\n5C append\n")
        for path in sorted(guard.AMENDED_PATHS):
            self.write(path, "old 5C")
        self.write("docs/stage3d5c/PLAN.md", "old observations")
        self.legacy = self.commit("old 5C head")
        for path in sorted(guard.AMENDED_PATHS | guard.NEW_PATHS):
            self.write(path, "amendment")
        self.submit = self.commit("amended submission")
        self.merged_tree = self.merge_tree(self.main, self.submit)
        self.activate(self.merged_tree, self.main, self.submit)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo).decode("ascii").strip()

    def write(self, path, content):
        file = self.repo / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content.encode("utf-8"))

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def reset(self, commit):
        self.git("checkout", "--detach", "-q", commit)

    def merge_tree(self, main, submitted):
        return self.git("merge-tree", "--write-tree", main, submitted)

    def activate(self, tree, *parents):
        args = [item for parent in parents for item in ("-p", parent)]
        merge = self.git("commit-tree", tree, *args, "-m", "provisional checkout")
        self.reset(merge)

    def verify(self, submit, *, main=None, tree=None):
        main = main or self.main
        tree = tree or self.git("rev-parse", f"{main}^{{tree}}")
        with patch.multiple(
            guard, MAIN_COMMIT=main, MAIN_TREE=tree, LEGACY_BASE=self.base, LEGACY_HEAD=self.legacy
        ):
            return guard.verify_checkout(self.repo, submit)

    def test_accepts_exact_main_and_ordered_parents(self):
        result = self.verify(self.submit)
        self.assertEqual(result["checkout_tree"], self.merged_tree)
        self.assertEqual(result["parents"], [self.main, self.submit])
        self.assertEqual(set(result["changed_paths"]), {
            "LOG.md", "docs/stage3d5c/PLAN.md", *guard.AMENDED_PATHS, *guard.NEW_PATHS,
        })

    def test_rejects_missing_submitted_identity_and_revision_expression(self):
        for invalid in (None, "", "HEAD", "0" * 39):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(
                ValueError, "INTEGRATION_SUBMITTED_HEAD_REQUIRED"
            ):
                self.verify(invalid)

    def test_rejects_wrong_pinned_main_tree(self):
        with self.assertRaisesRegex(ValueError, "INTEGRATION_MAIN_IDENTITY_MISMATCH"):
            self.verify(self.submit, tree="0" * 40)

    def test_rejects_wrong_main_reversed_parents_and_single_parent(self):
        for parents in (
            (self.base, self.submit),
            (self.submit, self.main),
            (self.main,),
            (self.main, self.base, self.submit),
        ):
            with self.subTest(parents=parents):
                self.activate(self.merged_tree, *parents)
                with self.assertRaisesRegex(ValueError, "INTEGRATION_PARENTS_MISMATCH"):
                    self.verify(self.submit)

    def test_rejects_submitted_head_other_than_second_parent(self):
        with self.assertRaisesRegex(ValueError, "INTEGRATION_PARENTS_MISMATCH"):
            self.verify(self.legacy)

    def test_rejects_submission_whose_parent_is_not_the_frozen_legacy_head(self):
        self.reset(self.submit)
        self.write("LOG.md", "different submission")
        replacement = self.commit("wrong submission parent")
        self.activate(self.merged_tree, self.main, replacement)
        with self.assertRaisesRegex(ValueError, "INTEGRATION_SUBMISSION_PARENT_MISMATCH"):
            self.verify(replacement)

    def test_rejects_unapproved_amendments_even_inside_original_5c_prefix(self):
        self.reset(self.legacy)
        self.git("read-tree", "--reset", "-u", self.submit)
        self.write("cad/stage3d5c/unapproved.py", "extra")
        replacement = self.commit("extra 5C path")
        self.activate(self.merged_tree, self.main, replacement)
        with self.assertRaisesRegex(ValueError, "INTEGRATION_AMENDMENT_PATHS_MISMATCH"):
            self.verify(replacement)

    def test_rejects_amended_path_with_unapproved_mode(self):
        self.reset(self.legacy)
        self.git("read-tree", "--reset", "-u", self.submit)
        self.git("update-index", "--chmod=+x", "cad/stage3d5c/run.py")
        replacement = self.git("commit-tree", self.git("write-tree"), "-p", self.legacy, "-m", "mode")
        # The synthetic commit keeps the index-only mode change. Clear the
        # disposable checkout before switching back to the clean merge tree.
        self.git("reset", "--hard", "-q", "HEAD")
        self.activate(self.merged_tree, self.main, replacement)
        with self.assertRaisesRegex(
            ValueError, r"^INTEGRATION_AMENDMENT_MODE_MISMATCH: cad/stage3d5c/run\.py$"
        ):
            self.verify(replacement)

    def test_accepts_single_fixture_repair_on_the_fixed_submission(self):
        self.reset(self.submit)
        for path in sorted(guard.FIXTURE_REPAIR_PATHS):
            self.write(path, "fixture repair")
        repair = self.commit("fixture repair")
        merged_tree = self.merge_tree(self.main, repair)
        self.activate(merged_tree, self.main, repair)
        with patch.object(guard, "FIXTURE_REPAIR_PARENT", self.submit):
            result = self.verify(repair)
        self.assertEqual(result["checkout_tree"], merged_tree)
        self.assertEqual(result["parents"], [self.main, repair])

    def test_rejects_fixture_repair_with_an_extra_change(self):
        self.reset(self.submit)
        for path in sorted(guard.FIXTURE_REPAIR_PATHS):
            self.write(path, "fixture repair")
        self.write("cad/stage3d5c/run.py", "out-of-scope change")
        repair = self.commit("fixture repair with an extra change")
        self.activate(self.merge_tree(self.main, repair), self.main, repair)
        with patch.object(guard, "FIXTURE_REPAIR_PARENT", self.submit):
            with self.assertRaisesRegex(ValueError, "INTEGRATION_FIXTURE_REPAIR_PATHS_MISMATCH"):
                self.verify(repair)

    def test_rejects_forged_merge_with_protected_blob_replaced(self):
        self.write("cad/original.fcstd", "wrong protected blob")
        self.git("add", "cad/original.fcstd")
        forged = self.git("write-tree")
        self.reset(self.git("rev-parse", "HEAD"))
        self.git("reset", "--hard", "-q", "HEAD")
        self.activate(forged, self.main, self.submit)
        with self.assertRaisesRegex(ValueError, "INTEGRATION_MERGE_TREE_MISMATCH"):
            self.verify(self.submit)

    def test_rejects_log_prefix_loss(self):
        self.reset(self.main)
        self.write("LOG.md", "existing log\nnew main line\n")
        changed_main = self.commit("new main has newer log")
        self.activate(self.merged_tree, changed_main, self.submit)
        with self.assertRaisesRegex(ValueError, "INTEGRATION_LOG_HISTORY_NOT_PRESERVED"):
            self.verify(self.submit, main=changed_main)

    def test_rejects_untracked_staged_and_unstaged_inputs(self):
        for state in ("untracked", "staged", "unstaged"):
            with self.subTest(state=state):
                if state == "untracked":
                    self.write("extra", "untracked")
                else:
                    self.write("cad/original.fcstd", "modified")
                    if state == "staged":
                        self.git("add", "cad/original.fcstd")
                with self.assertRaisesRegex(ValueError, "INTEGRATION_WORKTREE_DIRTY"):
                    self.verify(self.submit)
                if state == "untracked":
                    (self.repo / "extra").unlink()
                else:
                    self.git("reset", "--hard", "-q", "HEAD")


if __name__ == "__main__":
    unittest.main()
