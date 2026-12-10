"""Reply parsing, diff normalisation, and git patch application."""
import re

from worktree import sh


def parse_reply(reply):
    """Return (patch_kind, patch_text, confidence) from a raw model reply.

    patch_kind is in {'diff', 'files', None}; confidence is an int or None.
    """
    conf = None
    m = re.search(r"CONFIDENCE:\s*(\d{1,3})", reply, re.IGNORECASE)
    if m:
        conf = max(0, min(100, int(m.group(1))))

    diff_m = re.search(r"```diff\s*\n(.*?)```", reply, re.DOTALL)
    if diff_m and diff_m.group(1).strip():
        return "diff", diff_m.group(1), conf

    file_blocks = re.findall(
        r"```java\s*\n// FILE:\s*(\S+)\s*\n(.*?)```", reply, re.DOTALL)
    if file_blocks:
        return "files", file_blocks, conf
    return None, None, conf


def _normalise_diff(patch):
    """Add the git header the model often omits (`diff --git a/P b/P`
    plus `--- a/P` / `+++ b/P`). Leaves already-correct diffs untouched."""
    lines = patch.splitlines()
    out, path = [], None
    for ln in lines:
        m = re.match(r"^--- (.+)$", ln)
        if m and not m.group(1).startswith("a/"):
            path = m.group(1)
            out.append("--- a/" + path)
            continue
        m = re.match(r"^\+\+\+ (.+)$", ln)
        if m and not m.group(1).startswith("b/"):
            out.append("+++ b/" + m.group(1))
            continue
        out.append(ln)
    if path and not any(ln.startswith("diff --git") for ln in lines):
        out.insert(0, f"diff --git a/{path} b/{path}")
    return "\n".join(out) + "\n"


def apply_patch(worktree, kind, patch):
    """Apply a parsed diff or full-file replacement set to the worktree."""
    if kind == "diff":
        p = worktree / "model.patch"
        p.write_text(_normalise_diff(patch))
        r = sh(["git", "apply", "--check", "model.patch"], cwd=worktree)
        if r.returncode != 0:
            # Hunk line-counts wrong ("corrupt patch"): let git recount.
            r = sh(["git", "apply", "--recount", "--check", "model.patch"],
                   cwd=worktree)
        if r.returncode != 0:
            return False, f"patch does not apply cleanly:\n{r.stderr}"
        r = sh(["git", "apply", "--recount", "model.patch"], cwd=worktree)
        if r.returncode != 0:
            return False, f"patch apply failed:\n{r.stderr}"
        return True, ""
    if kind == "files":
        for rel, content in patch:
            target = worktree / rel
            if not target.exists():
                return False, f"model wrote unknown file {rel}"
            target.write_text(content)
        return True, ""
    return False, "no patch found in reply"
