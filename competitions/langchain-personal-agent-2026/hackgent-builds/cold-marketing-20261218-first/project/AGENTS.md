# Repository guidelines

Keep policy and catalog in founder_marketing/__init__.py, CLI and replay in __main__.py and optional Deep Agents integration in graph.py. Use four-space Python indentation and descriptive names. Keep fixture execution standard-library only. Add unittest regressions in tests/test_*.py.

Run from root with Python 3.11+. No compilation required. Install optional graph dependencies with python3 -m pip install -r requirements.txt. Run python3 -m unittest discover -s tests -v before submitting. Refresh evidence with python3 -m founder_marketing demo and python3 -m founder_marketing deep. Keep submission drafts in submission/. Build the archive with python3 package.py.

Use focused imperative commit subjects. Describe purpose and verification in pull requests, link related issues and include screenshots for visual changes.
