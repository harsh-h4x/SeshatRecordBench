import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


class CLITests(unittest.TestCase):
    def run_cli(self,*args):
        return subprocess.run([sys.executable,"-m","seshatrecordbench.cli",*map(str,args)],
                              capture_output=True,text=True,check=False)

    def test_validate_heldout(self):
        result=self.run_cli("validate","--cases",ROOT/"data/heldout/cases.jsonl","--gold",ROOT/"data/heldout/gold.jsonl")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout)["validated_cases"],40)

    def test_baseline_emits_valid_rows(self):
        result=self.run_cli("baseline","--cases",ROOT/"data/dev/cases.jsonl")
        self.assertEqual(result.returncode,0,result.stderr)
        rows=[json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(rows),20)
        self.assertTrue(all(row["evidence_ids"]==[] for row in rows))

    def test_missing_file_failure(self):
        result=self.run_cli("baseline","--cases",ROOT/"fictional-absent.jsonl")
        self.assertEqual(result.returncode,2)
        self.assertEqual(json.loads(result.stderr)["error"],"expected_regular_file")
