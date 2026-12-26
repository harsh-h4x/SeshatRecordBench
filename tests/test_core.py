import copy
import hashlib
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from seshatrecordbench import BenchmarkError, load_jsonl, score, validate
from seshatrecordbench.core import first_choice

ROOT = Path(__file__).resolve().parents[1]


def case(case_id="c1", family="timeline", split="dev"):
    choices={"timeline":["r1","r2","r3"],"abstention":["yes","no","unknown"]}[family]
    return {"case_id":case_id,"scenario_id":f"scenario-{case_id}","family":family,
            "split":split,"question":"Which supplied record resolves the fact?",
            "choices":choices,"records":[
                {"id":"r1","source_type":"direct record","text":"Synthetic event observed."},
                {"id":"r2","source_type":"direct record","text":"Second synthetic event observed."},
                {"id":"r3","source_type":"message","text":"Fictional unrelated note."}]}


def response(case_id="c1",answer="r1",evidence=None):
    return {"case_id":case_id,"answer":answer,"evidence_ids":["r1","r2"] if evidence is None else evidence}


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.c=[case()]
        self.g=[response()]

    def test_perfect_fixture_is_scorer_self_check(self):
        m=score(self.c,self.g,self.g)["metrics"]
        for name in ("answer_accuracy","evidence_set_accuracy","joint_accuracy","mean_evidence_f1"):
            self.assertEqual(m[name],1.0)

    def test_answer_wrong_exact_evidence(self):
        m=score(self.c,self.g,[response(answer="r2")])["metrics"]
        self.assertEqual(m["answer_accuracy"],0.0)
        self.assertEqual(m["evidence_set_accuracy"],1.0)
        self.assertEqual(m["joint_accuracy"],0.0)

    def test_answer_correct_partial_citation(self):
        m=score(self.c,self.g,[response(evidence=["r1"])])["metrics"]
        self.assertEqual(m["answer_accuracy"],1.0)
        self.assertEqual(m["evidence_set_accuracy"],0.0)
        self.assertEqual(m["mean_evidence_f1"],0.666667)

    def test_extra_citation_lowers_f1(self):
        m=score(self.c,self.g,[response(evidence=["r1","r2","r3"])])["metrics"]
        self.assertEqual(m["mean_evidence_f1"],0.8)
        self.assertEqual(m["joint_accuracy"],0.0)

    def test_citation_order_irrelevant(self):
        m=score(self.c,self.g,[response(evidence=["r2","r1"])])["metrics"]
        self.assertEqual(m["joint_accuracy"],1.0)

    def test_missing_is_zero_credit(self):
        m=score(self.c,self.g,[])["metrics"]
        self.assertEqual(m["missing_predictions"],1)
        self.assertEqual(m["answer_accuracy"],0.0)
        self.assertEqual(m["mean_evidence_f1"],0.0)

    def test_invalid_citation_or_answer_zeroes_prediction(self):
        for p in [response(evidence=["r1","not-a-record"]),response(evidence=["r1","r1"]),response(answer="other"),
                  {**response(),"extra":"field"}]:
            with self.subTest(p=p):
                m=score(self.c,self.g,[p])["metrics"]
                self.assertEqual(m["invalid_predictions"],1)
                self.assertEqual(m["answer_accuracy"],0.0)
                self.assertEqual(m["mean_evidence_f1"],0.0)

    def test_unknown_extra_id_rejected(self):
        with self.assertRaisesRegex(BenchmarkError,"prediction_has_unknown_case_id"):
            score(self.c,self.g,[response(case_id="other")])

    def test_duplicate_prediction_id_rejected(self):
        with self.assertRaisesRegex(BenchmarkError,"duplicate_prediction_case_id"):
            score(self.c,self.g,[response(),response()])

    def test_unknown_abstention_metrics(self):
        c=[case(family="abstention")]
        g=[response(answer="unknown",evidence=[])]
        m=score(c,g,g)["metrics"]
        self.assertEqual(m["abstention_answer_recall"],1.0)
        self.assertEqual(m["mean_evidence_f1"],1.0)
        m=score(c,g,[response(answer="yes",evidence=["r1"])])["metrics"]
        self.assertEqual(m["false_definite_answer_rate_on_unknown"],1.0)
        self.assertEqual(m["joint_accuracy"],0.0)

    def test_unknown_missing_not_counted_as_definite_claim(self):
        c=[case(family="abstention")];g=[response(answer="unknown",evidence=[])]
        m=score(c,g,[])["metrics"]
        self.assertEqual(m["false_definite_answer_rate_on_unknown"],0.0)
        self.assertEqual(m["abstention_answer_recall"],0.0)
        self.assertEqual(m["missing_predictions"],1)

    def test_mixed_split_rejected(self):
        c=self.c+[case("c2",split="heldout")]
        g=self.g+[response("c2")]
        with self.assertRaisesRegex(BenchmarkError,"mixed_case_splits"):
            validate(c,g)

    def test_duplicate_scenario_rejected(self):
        other=case("c2");other["scenario_id"]=self.c[0]["scenario_id"]
        with self.assertRaisesRegex(BenchmarkError,"duplicate_scenario"):
            validate(self.c+[other],self.g+[response("c2")])

    def test_gold_coverage_mismatch(self):
        with self.assertRaisesRegex(BenchmarkError,"gold_case_ids_do_not_match"):
            validate(self.c,[])

    def test_gold_abstention_evidence_convention(self):
        with self.assertRaisesRegex(BenchmarkError,"invalid_gold_evidence_convention"):
            validate([case(family="abstention")],[response(answer="unknown",evidence=["r1"])])

    def test_wrong_case_choices(self):
        c=copy.deepcopy(self.c);c[0]["choices"]=["r1","r4"]
        with self.assertRaisesRegex(BenchmarkError,"record_choices_do_not_match"):
            validate(c,self.g)

    def test_no_input_mutation(self):
        before=copy.deepcopy((self.c,self.g))
        score(self.c,self.g,self.g)
        self.assertEqual((self.c,self.g),before)

    def test_duplicate_json_keys_and_bad_shape(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"input.jsonl"
            for content, code in [('{"case_id":"x","case_id":"y"}',"duplicate_json_key"),
                                  ('[]',"expected_object"),('not json',"invalid_json")]:
                p.write_text(content,encoding="utf-8")
                with self.assertRaisesRegex(BenchmarkError,code):
                    load_jsonl(p)

    def test_file_bound(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"input.jsonl"
            p.write_bytes(b"x"*(4*1024*1024+1))
            with self.assertRaisesRegex(BenchmarkError,"file_too_large"):
                load_jsonl(p)


class DatasetTests(unittest.TestCase):
    def test_manifest_and_split_disjoint(self):
        manifest=json.loads((ROOT/"data"/"manifest.json").read_text())
        for path,expected in manifest["sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),expected)
        by_split={}
        text_by_split={}
        for split,count,per_family in (("dev",20,4),("heldout",40,8)):
            cases=load_jsonl(ROOT/"data"/split/"cases.jsonl")
            gold=load_jsonl(ROOT/"data"/split/"gold.jsonl")
            validate(cases,gold)
            self.assertEqual(len(cases),count)
            self.assertEqual(len(Counter(c["family"] for c in cases)),5)
            self.assertTrue(all(v==per_family for v in Counter(c["family"] for c in cases).values()))
            self.assertTrue(all("answer" not in c and "evidence_ids" not in c for c in cases))
            by_split[split]={c["scenario_id"] for c in cases}
            text_by_split[split]={r["text"] for c in cases for r in c["records"]}
            self.assertEqual(score(cases,gold,gold)["metrics"]["joint_accuracy"],1.0)
            self.assertLess(score(cases,gold,first_choice(cases))["metrics"]["joint_accuracy"],1.0)
        self.assertFalse(by_split["dev"] & by_split["heldout"])
        self.assertFalse(text_by_split["dev"] & text_by_split["heldout"])


if __name__=="__main__":
    unittest.main()
