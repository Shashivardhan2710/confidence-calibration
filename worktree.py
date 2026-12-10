"""Git worktree preparation, seed patch application, and shell helper."""
import shutil
import subprocess


def sh(cmd, cwd, timeout=None):
    """Run a subprocess in cwd and capture text output."""
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          timeout=timeout)


def fresh_worktree(repo, dest, seed_file):
    """Clean copy of the repo baseline + seed patch applied (if any)."""
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    archive = subprocess.run(["git", "archive", "HEAD"], cwd=repo,
                             capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(dest)], input=archive, check=True)
    # mvnw is stored non-executable in the git index; fix the mode.
    mvnw = dest / "mvnw"
    if mvnw.exists():
        mvnw.chmod(0o755)
    if seed_file:
        r = sh(["git", "apply", str(seed_file)], cwd=dest)
        if r.returncode != 0:
            raise RuntimeError(f"seed {seed_file} failed to apply:\n"
                               f"{r.stdout}\n{r.stderr}")
