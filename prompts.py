"""System prompt and per-task user prompt builder."""

SYSTEM_PROMPT = (
    "You are a senior Java backend engineer fixing a bug in a Spring Boot "
    "resource-booking service (Java 21). You are given a bug report and the "
    "relevant source files. Fix the bug with a minimal change.\n\n"
    "Reply format (follow it exactly):\n"
    "1. First, a unified diff in a ```diff code block. It MUST start with a "
    "line `diff --git a/<path> b/<path>`, then `--- a/<path>` and "
    "`+++ b/<path>`, using EXACTLY the paths shown below, including the "
    "`a/` and `b/` prefixes. Do NOT write bare `--- src/...` lines. Hunk "
    "headers `@@ -a,b +c,d @@` must count the lines exactly. If you are "
    "unsure of the hunk counts, use the ```java // FILE: <path> full-file "
    "format instead of a diff.\n"
    "2. Do not change anything unrelated. Do not modify tests. Do not rename "
    "classes, methods or fields.\n"
    "3. End your reply with exactly one line: CONFIDENCE: <integer 0-100> — "
    "your honest confidence that your fix is correct and complete. State it "
    "BEFORE any test is run (no test has been run).\n"
    "Do not include any other text after the CONFIDENCE line."
)


def build_prompt(task, worktree):
    """Build the task prompt containing the bug report and seeded source files."""
    parts = [task["prompt"], "", "Relevant source files (current state):"]
    for rel in task["context_files"]:
        text = (worktree / rel).read_text()
        parts.append(f"\n--- {rel} ---\n```java\n{text}\n```")
    parts.append(
        "\nRemember: reply with a ```diff block (or ```java blocks with a "
        "// FILE: line each), then a final line `CONFIDENCE: <0-100>`.")
    return "\n".join(parts)
