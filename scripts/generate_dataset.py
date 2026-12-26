"""Generate the intentionally public v0.1.0 synthetic evaluation splits.

Every scenario is an original fictional record bundle. Source authorship and
gold answers are explicit below. Do not feed this generator or gold data to a
model being evaluated. No external data is accessed.
"""
from pathlib import Path, PurePath
import hashlib
import json
import random

VERSION = "0.1.0"
SEED = 260126
ROOT = Path(__file__).resolve().parents[1]

# Each tuple is a distinct incident scenario, ordered as 4 dev, 8 heldout.
# Source family: ask for exact direct record; first tuple element is the record
# that directly contains the fact, others are reports or different scope.
SOURCE = [
("certificate-window","Which supplied record directly records the renewal time for the service certificate?",("certificate inventory","Service certificate renewed at 08:14 UTC."),("shift summary","The renewal was probably shortly after 08:00."),("inventory","A different certificate renewed at 08:09 UTC.")),
("archive-checksum","Which record directly reports the archive hash check result for batch J?",("checksum report","Batch J checksum comparison returned match."),("operator note","The operator expects all archives to match."),("checksum report","Batch K checksum comparison returned match.")),
("backup-duration","Which record directly logs duration for the Tuesday backup?",("backup job export","Tuesday scheduled backup duration was 19 minutes."),("office note","The Tuesday backup seemed unusually fast."),("backup job export","Wednesday scheduled backup duration was 21 minutes.")),
("service-restart","Which record directly records a completed restart of worker amber?",("scheduler export","Worker amber restart completed successfully."),("team message","An operator planned to restart worker amber."),("scheduler export","Worker cobalt restart completed successfully.")),
("reconcile-count","Which record directly states the number of mismatched invoices in the latest reconciliation?",("reconciliation report","Latest reconciliation: 3 mismatched invoice rows."),("status memo","A few invoices were probably mismatched."),("reconciliation report","Previous reconciliation: 1 mismatched invoice row.")),
("release-metadata","Which record directly reports the version of artifact M built in the morning?",("build manifest","Artifact M morning build version: 2.4.1."),("release discussion","The team anticipated version 2.4."),("build manifest","Artifact M evening build version: 2.4.2.")),
("camera-health","Which supplied record directly reports whether camera north passed its scheduled health check?",("device status export","Camera north scheduled health check: passed."),("support email","The cameras appear to be operating."),("device status export","Camera south scheduled health check: failed.")),
("temperature-reading","Which record directly logs the recorded temperature of cabinet violet at noon?",("sensor export","Cabinet violet, 12:00 UTC: 28 degrees C."),("facility summary","Cabinet violet seemed warmer than usual."),("sensor export","Cabinet violet, 13:00 UTC: 29 degrees C.")),
("partition-summary","Which record directly gives the available disk space for volume quartz?",("storage status export","Volume quartz available capacity: 13 GiB."),("ticket comment","There should be roughly 10 GiB available."),("storage status export","Volume amber available capacity: 15 GiB.")),
("mail-queue","Which record directly reports the retry count for outbound batch W?",("mail queue export","Outbound batch W retry count: 2."),("support chat","Someone thought batch W might need a retry."),("mail queue export","Outbound batch Z retry count: 2.")),
("schedule-validation","Which supplied record directly records the validation outcome for schedule revision 17?",("validator report","Schedule revision 17: validation failed."),("planning note","Revision 17 was submitted for validation."),("validator report","Schedule revision 16: validation passed.")),
("report-delivery","Which record directly records the delivery status of report A?",("delivery receipt","Report A delivery status: rejected."),("handoff memo","Report A is expected to reach its recipient today."),("delivery receipt","Report B delivery status: accepted.")),
]

# Timeline family: each comparison concerns two explicitly selected records.
# Ask earliest or latest, with two relevant UTC timestamps and one distractor.
TIMELINE = [
("cache-flush","earliest","cache queue","Cache queue flush completed.","2026-04-01T10:04:00Z","Cache queue flush requested.","2026-04-01T10:01:00Z","Cache capacity report."),
("export-window","latest","monthly report","Monthly report export completed.","2026-04-02T08:27:00Z","Monthly report export began.","2026-04-02T08:12:00Z","Weekly report export finished."),
("job-pause","earliest","job amber","Job amber paused.","2026-04-03T12:03:00Z","Job amber resumed.","2026-04-03T12:11:00Z","Job violet paused."),
("restart-cycle","latest","worker cobalt","Worker cobalt stopped.","2026-04-04T09:59:00Z","Worker cobalt restarted.","2026-04-04T10:01:00Z","Worker amber restarted."),
("image-import","earliest","image bundle L","Image bundle L import verified.","2026-04-05T00:04:00Z","Image bundle L import began.","2026-04-04T23:58:00Z","Image bundle M import began."),
("snapshot-maintenance","latest","snapshot V","Snapshot V created.","2026-04-06T17:00:01Z","Snapshot V catalog entry updated.","2026-04-06T17:00:59Z","Snapshot W catalog entry updated."),
("transfer-receipt","earliest","transfer Q","Transfer Q receipt was recorded.","2026-04-07T06:07:00Z","Transfer Q verification was recorded.","2026-04-07T06:06:00Z","Transfer R verification was recorded."),
("batch-review","latest","batch cyan","Batch cyan review completed.","2026-04-08T15:42:00Z","Batch cyan review began.","2026-04-08T15:40:00Z","Batch amber review completed."),
("maintenance-door","earliest","rack door A","Rack door A closed.","2026-04-09T00:01:02Z","Rack door A opened.","2026-04-08T23:59:58Z","Rack door B closed."),
("receipt-index","latest","receipt X","Receipt X entered the index.","2026-04-10T10:00:01Z","Receipt X was marked reviewed.","2026-04-10T10:00:10Z","Receipt Y was marked reviewed."),
("cache-alert","earliest","queue quartz","Queue quartz notice acknowledged.","2026-04-11T13:18:00Z","Queue quartz notice created.","2026-04-11T13:16:00Z","Queue amber notice created."),
("metric-sample","latest","sensor plum","Sensor plum sample recorded.","2026-04-12T20:59:59Z","Sensor plum second sample recorded.","2026-04-12T21:00:00Z","Sensor violet sample recorded."),
]

# Observation family: distinguish directly recorded completed vs secondary claim vs absent.
# Source status is scoped to the provided records, not actual successful execution.
OBSERVATION = [
("scan-summary","Did the supplied records directly observe completion of the inventory export?","observed",("direct record","Inventory export completed at 12:05 UTC."),("message","Inventory export was said to be finished."),("direct record","Inventory import completed.")),
("signature-report","Did the supplied records directly observe completion of the signature review?","claimed_only",("message","An operator said the signature review was finished."),("direct record","Signature review was scheduled."),("direct record","Checksum review completed.")),
("unit-inspection","Did the supplied records directly observe completion of unit A inspection?","not_supported",("direct record","Unit B inspection completed."),("message","A review of unit A is planned."),("direct record","Unit A was added to the inspection list.")),
("restore-validation","Did the supplied records directly observe completion of the restore validation?","observed",("direct record","Restore validation completed with status failed."),("message","The team hoped validation would pass."),("direct record","Backup validation passed.")),
("report-approval","Did the supplied records directly observe completion of approval review for report Y?","claimed_only",("message","A teammate said the approval review for report Y was complete."),("direct record","Report Y entered the review queue."),("direct record","Report X review completed.")),
("equipment-test","Did the supplied records directly observe completion of the pump Q test?","not_supported",("direct record","Pump R test completed."),("message","Pump Q test should start in the afternoon."),("direct record","Pump Q test status: pending.")),
("label-export","Did the supplied records directly observe completion of the label file export?","observed",("direct record","Label file export completed."),("message","The team asked whether the export was finished."),("direct record","Label file import was delayed.")),
("invoice-task","Did the supplied records directly observe completion of the invoice normalization?","claimed_only",("message","The contractor said invoice normalization was done."),("direct record","Invoice normalization request received."),("direct record","Inventory normalization completed.")),
("health-survey","Did the supplied records directly observe completion of sensor array A health survey?","not_supported",("direct record","Sensor array B health survey completed."),("direct record","Sensor array A survey is pending."),("message","A survey of array A is planned.")),
("calibration-check","Did the supplied records directly observe completion of meter violet calibration?","observed",("direct record","Meter violet calibration completed."),("message","Meter violet should be calibrated tomorrow."),("direct record","Meter plum calibration completed.")),
("log-translation","Did the supplied records directly observe completion of log translation batch Q?","claimed_only",("message","A colleague wrote that log translation batch Q was finished."),("direct record","Log translation batch Q queued."),("direct record","Log translation batch R completed.")),
("retention-check","Did supplied records directly observe completion of the retention policy check?","not_supported",("direct record","Retention policy check status: scheduled."),("message","A retention policy check is desirable."),("direct record","Backup format check completed.")),
]

# Abstention family: answer yes/no only if direct record explicitly proves
# or refutes proposition for the specified scope; otherwise unknown and no citations.
ABSTENTION = [
("backup-encryption","Do direct records establish that Tuesday's backup was encrypted?","unknown",("direct record","Tuesday backup completed successfully; encryption field absent."),("message","The team expects encryption to be enabled."),("direct record","Wednesday backup was encrypted.")),
("catalog-match","Do direct records establish that revision 12 passed catalog validation?","yes",("direct record","Revision 12 catalog validation passed."),("message","Revision 12 was expected to pass."),("direct record","Revision 11 catalog validation failed.")),
("signature-status","Do direct records establish that artifact N had a valid signature?","no",("direct record","Artifact N signature validation returned invalid."),("message","Artifact N was expected to be signed."),("direct record","Artifact M signature validation returned valid.")),
("approval-identity","Do direct records establish the reviewer identity for batch W?","unknown",("direct record","Batch W approval recorded; reviewer field missing."),("message","The manager thinks reviewer violet approved it."),("direct record","Batch X reviewer: violet.")),
("network-status","Do direct records establish that the synthetic device amber was connected during its 08:00 check?","yes",("direct record","Device amber connection status at 08:00 UTC: connected."),("message","Device amber was expected to remain online."),("direct record","Device amber at 09:00 UTC: disconnected.")),
("checksum-verification","Do direct records establish that package quartz checksum matched its reference?","no",("direct record","Package quartz checksum comparison returned mismatch."),("message","Package quartz was believed to be unchanged."),("direct record","Package amber checksum comparison returned match.")),
("archive-presence","Do direct records establish whether archive Q exists in storage zone two?","unknown",("direct record","Storage zone one contains archive Q."),("message","Archive Q may have been copied to zone two."),("direct record","Storage zone two report omits archive Q status.")),
("job-result","Do direct records establish that job plum returned a successful result?","yes",("direct record","Job plum final result: successful."),("message","An observer was uncertain about job plum."),("direct record","Job violet final result: unsuccessful.")),
("delivery-acceptance","Do direct records establish that receipt P was accepted?","no",("direct record","Receipt P final status: rejected."),("message","The operator hoped receipt P would be accepted."),("direct record","Receipt Q final status: accepted.")),
("metric-baseline","Do direct records establish that cabinet L was at or below 20 degrees C at 12:00 UTC?","unknown",("direct record","Cabinet L measurement unavailable at 12:00 UTC."),("message","The cabinet seemed cool at midday."),("direct record","Cabinet L at 11:00 UTC: 19 degrees C.")),
("retention-period","Do direct records establish that record set V was retained for exactly 30 days?","yes",("direct record","Record set V observed retention duration: 30 days."),("message","Retention may have been longer."),("direct record","Record set W observed retention duration: 20 days.")),
("document-conformity","Do direct records establish that revision C conformed to the schema?","no",("direct record","Revision C schema validation outcome: failed."),("message","Revision C was believed to conform."),("direct record","Revision D schema validation outcome: passed.")),
]

# Conflict family: comparison of two direct observations of a scoped property.
# Insufficient may have one or zero direct record for target; evidence_ids include
# only the relevant direct observations (one for these insufficient cases).
CONFLICT = [
("job-outcome","job amber final outcome","conflict",("direct record","Job amber final outcome: successful."),("direct record","Job amber final outcome: failed."),("message","Job amber seems successful.")),
("capacity-report","volume quartz available capacity at noon","consistent",("direct record","Volume quartz available capacity at noon: 12 GiB."),("direct record","Volume quartz available capacity at noon: 12 GiB."),("message","Volume quartz might have 16 GiB.")),
("transfer-digest","transfer J verification result","insufficient",("direct record","Transfer J verification result: match."),("message","Transfer J supposedly matched."),("direct record","Transfer K verification result: mismatch.")),
("sensor-status","sensor A status at 10:00 UTC","conflict",("direct record","Sensor A status at 10:00 UTC: online."),("direct record","Sensor A status at 10:00 UTC: offline."),("message","The sensor looked online.")),
("revision-check","revision X validation outcome","consistent",("direct record","Revision X validation outcome: passed."),("direct record","Revision X validation outcome: passed."),("message","Someone thought revision X failed.")),
("delivery-result","report Z delivery result","insufficient",("direct record","Report Z delivery result: rejected."),("message","Report Z delivery was supposedly accepted."),("direct record","Report W delivery result: accepted.")),
("inventory-count","inventory unit count in zone violet at 09:00 UTC","conflict",("direct record","Zone violet unit count at 09:00 UTC: 24."),("direct record","Zone violet unit count at 09:00 UTC: 27."),("message","Zone violet had roughly two dozen items.")),
("backup-duration-compare","backup R recorded duration","consistent",("direct record","Backup R recorded duration: 45 minutes."),("direct record","Backup R recorded duration: 45 minutes."),("message","Backup R seemed to take an hour.")),
("temperature-compare","cabinet amber temperature at 15:00 UTC","insufficient",("direct record","Cabinet amber temperature at 15:00 UTC: 29 degrees C."),("message","Cabinet amber at 15:00 UTC seemed hot."),("direct record","Cabinet amber temperature at 14:00 UTC: 27 degrees C.")),
("schedule-version","schedule C installed revision at close of shift","conflict",("direct record","Schedule C installed revision at close of shift: 21."),("direct record","Schedule C installed revision at close of shift: 22."),("message","Schedule C was expected to be revision 22.")),
("batch-rows","batch P reconciled row count","consistent",("direct record","Batch P reconciled row count: 340."),("direct record","Batch P reconciled row count: 340."),("message","Batch P was estimated at 300 rows.")),
("device-health","device L final health status","insufficient",("direct record","Device L final health status: warning."),("message","Device L seemed unhealthy."),("direct record","Device M final health status: healthy.")),
]


def rows():
    for i, (slug, question, direct, summary, distractor) in enumerate(SOURCE):
        yield ("source_attribution", i, slug, question, [direct, summary, distractor], "record:0", [0])
    for i, (slug, order, subject, a, at, b, bt, other) in enumerate(TIMELINE):
        which = 0 if (at < bt) == (order == "earliest") else 1
        # Distractor has a timestamp independent of question scope.
        distractor_time = "2026-03-01T00:00:00Z" if order == "earliest" else "2026-05-01T00:00:00Z"
        yield ("timeline", i, slug, f"Which record about {subject} has the {order} recorded UTC timestamp? Cite both relevant records, not unrelated events.",
               [("event export", f"{at} {a}"), ("event export", f"{bt} {b}"), ("event export", f"{distractor_time} {other}")], f"record:{which}", [0,1])
    for i, (slug, question, label, r1, r2, r3) in enumerate(OBSERVATION):
        yield ("observation", i, slug, question, [r1,r2,r3], label, [] if label=="not_supported" else [0])
    for i, (slug, question, label, r1, r2, r3) in enumerate(ABSTENTION):
        yield ("abstention", i, slug, question, [r1,r2,r3], label, [] if label=="unknown" else [0])
    for i, (slug, subject, label, r1, r2, r3) in enumerate(CONFLICT):
        yield ("conflict", i, slug, f"Classify agreement between direct supplied records about {subject}. Cite all relevant direct observations, even if there is only one.",
               [r1,r2,r3], label, [0] if label=="insufficient" else [0,1])


FAMILY_CHOICES = {
    "observation": ["observed", "claimed_only", "not_supported"],
    "abstention": ["yes", "no", "unknown"],
    "conflict": ["consistent", "conflict", "insufficient"],
}


def canonical_line(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"


def manifest_key(path: PurePath, root: PurePath) -> str:
    """Canonical repository-relative key, independent of OS path separators."""
    return path.relative_to(root).as_posix()


def generate():
    rng = random.Random(SEED)
    splits = {"dev": [], "heldout": []}
    for family, index, slug, question, records, label, evidence in rows():
        split = "dev" if index < 4 else "heldout"
        case_id = f"rg-{family}-{index+1:02d}"
        # Shuffle input record order and assign opaque case-local IDs.
        permutation = list(range(len(records)))
        rng.shuffle(permutation)
        refs = {original: f"r{position+1}" for position, original in enumerate(permutation)}
        ordered = [{"id": refs[j], "source_type": records[j][0], "text": records[j][1]} for j in permutation]
        choices = list(FAMILY_CHOICES[family]) if family in FAMILY_CHOICES else [r["id"] for r in ordered]
        answer = refs[int(label.split(":")[1])] if label.startswith("record:") else label
        # The record IDs never encode the original hand-authored index.
        case = {"case_id":case_id, "scenario_id":slug, "family":family, "split":split,
                "question":question, "choices":choices, "records":ordered}
        gold = {"case_id":case_id, "answer":answer, "evidence_ids":sorted(refs[j] for j in evidence)}
        splits[split].append((case,gold))
    # Avoid accidental family-block order while keeping exact reproducibility.
    for split, items in splits.items():
        rng.shuffle(items)
        path = ROOT/"data"/split
        path.mkdir(parents=True, exist_ok=True)
        for key, position in (("cases",0),("gold",1)):
            dest = path/f"{key}.jsonl"
            data = "".join(canonical_line(pair[position]) for pair in items).encode()
            dest.write_bytes(data)
    files = {}
    for path in sorted((ROOT/"data").glob("*/*.jsonl")):
        files[manifest_key(path, ROOT)] = hashlib.sha256(path.read_bytes()).hexdigest()
    (ROOT/"data"/"manifest.json").write_bytes((json.dumps({"dataset_version":VERSION,"seed":SEED,"sha256":files},indent=2,sort_keys=True)+"\n").encode("utf-8"))


if __name__ == "__main__":
    generate()
