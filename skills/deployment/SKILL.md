---
name: deployment
description: Commit the project with git and push it.
---
Only continue if tests passed is True, otherwise say deployment was skipped.
Add a .gitignore, then run these with run_command: git init -b main, git add -A, and git -c user.name=agent -c user.email=agent@example.com commit -m "first version".
If REPO_URL is set in the environment, run git remote add origin with it and git push -u origin main. If not, explain how the user can push it themselves.
