"""Makes the working copy a git repository: the env files and db-objects.json committed before the newest migration."""
import os
import subprocess


def git(*args, date=None):
    env = dict(os.environ)
    if date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = date
    subprocess.run(["git", "-c", "user.name=check", "-c", "user.email=check@example.com"] + list(args),
                   check=True, env=env, stdout=subprocess.DEVNULL)


with open(".gitignore", "w") as gitignore:
    gitignore.write(".debee.env\n")
with open("db-objects.json", "w") as report:  # the harness never copies db-objects.* into a working copy
    report.write("[]\n")
git("init", "-q")
git("add", ".gitignore", "debee.env", ".debee.prod.env", "db-objects.json", "001_first.sql")
git("commit", "-q", "-m", "first", date="2026-01-01T10:00:00")
git("add", "003_third.sql")
git("commit", "-q", "-m", "newer migration", date="2026-02-01T10:00:00")
