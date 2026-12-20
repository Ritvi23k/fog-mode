# Fog Mode public demo tests

Run `python3 -m unittest discover -s tests -v` from the repository root. The tests send six forecast requests to the public Sydney API. No credentials or third-party packages are needed. Set FOG_URL to http://127.0.0.1:8765 to target a running local copy instead.

The planner and tests share frontend/src/examples.json. Mathura checks a 22-minute shortfall. Kanpur checks 10, 15 and 25 minutes of walking. Delhi checks 45 minutes between stations plus 15 minutes on foot. The single-train case checks arrival time and all four delay bands. These are regression expectations for the deployed model, not measured accuracy.

GitHub Actions builds the frontend and tests a local server on each push and pull request. Manual runs also test the public endpoint.
