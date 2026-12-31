"""Verify the frozen main integration of the Stage 3-D-5C submission."""

import os
from pathlib import Path
import re
import subprocess


MAIN_COMMIT = "cac252e1c2b2f4f8a3ce815c3c662681f90b2b47"
MAIN_TREE = "4cde5d0284b8dd6bafa33b5bcd0886bcabb74042"
LEGACY_BASE = "6ed080ff38e50c7cb808d42ff0c36aeafc118ecd"
LEGACY_HEAD = "bbf76540baa866c32b9c35612c6738dd679d72be"
FIXTURE_REPAIR_PARENT = "752df3f28c668904edcbbe44d8895ac0a892cd2a"
FIXTURE_REPAIR_PATHS = {
    "cad/stage3d5c/integration_preservation.py",
    "cad/stage3d5c/test_integration_preservation.py",
}
AMENDED_PATHS = {".github/workflows/stage3d5c.yml", "cad/stage3d5c/run.py"}
NEW_PATHS = {
    "cad/stage3d5c/integration_preservation.py",
    "cad/stage3d5c/test_integration_preservation.py",
}


def git(repo, *args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-c", f"safe.directory={repo}", *args],
        cwd=repo,
    )


def tree_entries(repo, revision):
    entries = {}
    for record in git(repo, "ls-tree", "-rz", "--full-tree", revision).split(b"\0")[:-1]:
        metadata, path = record.split(b"\t", 1)
        entries[path.decode("utf-8")] = tuple(metadata.decode("ascii").split())
    return entries


def differences(before, after):
    return {path for path in before.keys() | after.keys() if before.get(path) != after.get(path)}


def require_paths_equal(actual, expected, error):
    unexpected = sorted(actual - expected)
    missing = sorted(expected - actual)
    if unexpected or missing:
        raise ValueError(f"{error}: unexpected={unexpected}, missing={missing}")


def commit_identity(repo, revision):
    commit, tree, *parents = git(repo, "show", "-s", "--format=%H %T %P", revision).decode("ascii").split()
    return commit, tree, parents


def verify_checkout(repo, submitted_head):
    """Return the exact base and checkout identities after verifying the full tree."""
    if not re.fullmatch(r"[0-9a-f]{40}", submitted_head or ""):
        raise ValueError("INTEGRATION_SUBMITTED_HEAD_REQUIRED")

    main_commit, main_tree, _ = commit_identity(repo, MAIN_COMMIT)
    if (main_commit, main_tree) != (MAIN_COMMIT, MAIN_TREE):
        raise ValueError("INTEGRATION_MAIN_IDENTITY_MISMATCH")

    checkout, checkout_tree, parents = commit_identity(repo, "HEAD")
    if parents != [main_commit, submitted_head]:
        raise ValueError("INTEGRATION_PARENTS_MISMATCH")
    submitted, submitted_tree, submitted_parents = commit_identity(repo, submitted_head)
    if submitted != submitted_head or submitted_parents not in ([LEGACY_HEAD], [FIXTURE_REPAIR_PARENT]):
        raise ValueError("INTEGRATION_SUBMISSION_PARENT_MISMATCH")

    legacy_base = tree_entries(repo, LEGACY_BASE)
    legacy = tree_entries(repo, LEGACY_HEAD)
    submission = tree_entries(repo, submitted_tree)
    if submitted_parents == [FIXTURE_REPAIR_PARENT]:
        require_paths_equal(
            differences(tree_entries(repo, FIXTURE_REPAIR_PARENT), submission),
            FIXTURE_REPAIR_PATHS,
            "INTEGRATION_FIXTURE_REPAIR_PATHS_MISMATCH",
        )
    amendment = differences(legacy, submission)
    require_paths_equal(amendment, AMENDED_PATHS | NEW_PATHS, "INTEGRATION_AMENDMENT_PATHS_MISMATCH")
    for path in sorted(amendment):
        if submission.get(path, ())[:2] != ("100644", "blob"):
            raise ValueError(f"INTEGRATION_AMENDMENT_MODE_MISMATCH: {path}")
        if (path in legacy) != (path in AMENDED_PATHS):
            raise ValueError(f"INTEGRATION_AMENDMENT_KIND_MISMATCH: {path}")

    main = tree_entries(repo, main_tree)
    expected = main.copy()
    allowed = differences(legacy_base, legacy) | amendment
    for path in sorted(allowed):
        if path not in submission:
            raise ValueError(f"INTEGRATION_SUBMISSION_PATH_MISSING: {path}")
        if path == "LOG.md":
            prefix = git(repo, "show", f"{main_commit}:{path}")
            log = git(repo, "show", f"{submitted}:{path}")
            if not log.startswith(prefix) or len(log) == len(prefix):
                raise ValueError("INTEGRATION_LOG_HISTORY_NOT_PRESERVED")
        elif path in main:
            raise ValueError(f"INTEGRATION_ADDITION_COLLIDES_WITH_MAIN: {path}")
        expected[path] = submission[path]

    merged = tree_entries(repo, checkout_tree)
    mismatches = differences(expected, merged)
    if mismatches:
        raise ValueError(f"INTEGRATION_MERGE_TREE_MISMATCH: {sorted(mismatches)}")
    if git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignore-submodules=none"):
        raise ValueError("INTEGRATION_WORKTREE_DIRTY")

    return {
        "base": main_commit,
        "base_tree": main_tree,
        "checkout": checkout,
        "checkout_tree": checkout_tree,
        "parents": parents,
        "submitted_tree": submitted_tree,
        "changed_paths": sorted(allowed),
    }


if __name__ == "__main__":
    import json

    print(json.dumps(verify_checkout(Path.cwd().resolve(), os.environ.get("SUBMITTED_HEAD"))))
