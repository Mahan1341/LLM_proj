SciAudit: P49 baseline and agent experiment

Historical development instructions; see the root README for the final project.

Extract into the existing SciAudit project root. Preserve the teacher's schemas
and previously generated data/papers/P49.json.

From the project's active Python virtual environment:
  python -m pip install -r requirements-stage4.txt
  python -m unittest discover -s tests -p test_stage4.py -v
  python run_p49_gemini.py

Paste a valid Gemini API key at the hidden terminal prompt and press Enter.
The launcher uses gemini-3.5-flash-lite for both methods. The key is passed to
child processes through their environment, not written to a file.
One connectivity check is performed before the 18 experimental requests.
The connectivity check is not part of the scientific experiment.

Successful execution creates a new timestamped directory and ZIP in outputs/.
The archive includes raw predictions and intermediate logs. If a call fails,
partial files and logs remain in the output directory; no data are fabricated.
No gold annotations or AI-draft annotations are provided as model inputs.
