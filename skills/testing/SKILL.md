---
name: testing
description: Run the tests and fix failures.
---
Run pip install -r requirements.txt, then python -m pytest -q.
If everything passes, call tests_passed with a one line summary.
If something fails, read the code, fix the real problem with write_file (never edit a test just to make it pass) and run the tests again.
