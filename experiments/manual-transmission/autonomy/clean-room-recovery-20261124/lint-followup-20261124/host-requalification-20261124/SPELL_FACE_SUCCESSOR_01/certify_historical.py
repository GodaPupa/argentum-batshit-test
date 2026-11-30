"""Versioned read-only certification of the recovered failed hosted evidence."""
from pathlib import Path
import argparse, base64, hashlib, importlib.util, json, subprocess, tempfile
import sys
sys.dont_write_bytecode = True
parser = argparse.ArgumentParser()
parser.add_argument("--repo", type=Path, required=True)
parser.add_argument("--live-head", required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
root = args.repo.resolve()
namespace = "experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124"
directory = namespace + "/ARTIFACT_RECOVERY_01"
evidence_commit = "d4e91b9fa7cea9eb798ee23590de52111a169fd8"
source = "9ae883029afe28e1969179b00343e2ebafc836e8"
record = "experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114"
def git(*cmd):
    return subprocess.check_output(["git", *cmd], cwd=root)
def raw(commit, name):
    return git("show", commit + ":" + directory + "/" + name)
def sha(data):
    return hashlib.sha256(data).hexdigest()
def read(data):
    return json.loads(data)
head = git("ls-remote", "origin", "refs/heads/manual-transmission/clean-room-recovery-20261124").decode().split()[0]
assert head == args.live_head
git("merge-base", "--is-ancestor", evidence_commit, head)
expected = read(raw(evidence_commit, "EXPECTED.json"))
assert expected["already_received"] is None and expected["prior_receipt_count"] is None
invocation = read(raw(evidence_commit, "RECEIVING_INVOCATION.json"))
assert invocation["actual_invocations"] == 1 and invocation["formal_receipt_exists"] is False
assert "non-integer counter prior_receipt_count" in invocation["stderr"]
download = read(raw(evidence_commit, "DOWNLOAD.json"))
assert download["actual_invocations"] == 1 and download["integrity_verified"] is True
index = read(raw(evidence_commit, "ARCHIVE_PARTS.json"))
assert index["bytes"] == 8308418
assert index["sha256"] == "499b2c7a84f5507adc4862a11f9a7c0c976e9ee54d3b9552f7a4be6adfd4f227"
assert len(index["parts"]) == 19
chunks = []
for part in index["parts"]:
    name = part["file"]
    encoded = raw(evidence_commit, name)
    assert encoded == raw(head, name), "live published part differs"
    assert encoded.endswith(b"\n")
    b = base64.b64decode(encoded[:-1], validate=True)
    assert base64.b64encode(b) + b"\n" == encoded
    assert len(b) == part["bytes"] and sha(b) == part["sha256"]
    chunks.append(b)
archive = b"".join(chunks)
assert len(archive) == index["bytes"] and sha(archive) == index["sha256"]
for name in ["ARCHIVE_PARTS.json", "EXPECTED.json", "DOWNLOAD.json", "RECEIVING_INVOCATION.json",
             "GITHUB_RUN.json", "GITHUB_JOB.json", "GITHUB_ARTIFACT.json", "INTEGRITY_REVIEW.json"]:
    assert raw(evidence_commit, name) == raw(head, name), "live evidence differs: " + name
receiver_path = root / namespace / "receive_hosted.py"
assert sha(receiver_path.read_bytes()) == "0a913cf180cd7877198174ba8f8a5e9770472751312bf5cf181d95dfc58e1711"
spec = importlib.util.spec_from_file_location("historical_receiver", receiver_path)
receiver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(receiver)
receiver.configure(root)
assert git("rev-parse", source + "^{tree}").decode().strip() == expected["source_tree"]
with tempfile.TemporaryDirectory(prefix="manual-historical-cert-") as temporary:
    scratch = Path(temporary)
    zip_path = scratch / "original.zip"
    zip_path.write_bytes(archive)
    extracted = scratch / "extracted"
    files = receiver.unpack(zip_path, extracted, expected)
    qualification = extracted / "qualification"
    inner = json.loads((qualification / "MANIFEST.json").read_text())
    observed = {p.relative_to(qualification).as_posix(): sha(p.read_bytes()) for p in qualification.rglob("*") if p.is_file() and p != qualification / "MANIFEST.json"}
    assert inner == observed
    pins = json.loads(git("show", source + ":" + record + "/CANDIDATE_PINS.json"))
    assert json.loads((qualification / "CANDIDATE_PINS.json").read_text()) == pins
    assert len(pins["bindings"]) == 378
    for path, pin in pins["bindings"].items():
        value = (qualification / "frozen-source" / path).read_bytes()
        assert len(value) == pin["bytes"] and sha(value) == pin["sha256"]
        assert value == git("show", source + ":" + path)
    restoration = json.loads((qualification / "RESTORATION.json").read_text())
    assert restoration["exact_normal_bytes"] is True and restoration["bindings"] == pins["bindings"]
    context = receiver.verify_expected_topology(expected)
    assert json.loads((extracted / "RECOVERY_EVENT.json").read_text()) == context
    contract = json.loads((extracted / "READINESS_CONTRACT.json").read_text())
    assert contract == receiver._READINESS_CONTRACT
    readiness = receiver._READINESS_MODULE.audit_readiness(extracted, contract, context)
    assert readiness["state"] == "READINESS_AUDIT_PASS"
    try:
        receiver._BASE.audit_all(qualification)
        raise AssertionError("historical failed audit unexpectedly passed")
    except ValueError as exc:
        message = str(exc)
        assert "identity/multiplicity mismatch" in message and "ordinary" in message
    runtime = json.loads((extracted / "HOSTED_RUN.json").read_text())
    assert runtime["qualification_returncode"] == 1 and runtime["admitted"] is False
result = {"schema":"manual-transmission/historical-recovery-certification/v1",
          "state":"AUTHENTIC_FAILURE_EVIDENCE_CERTIFIED", "evidence_commit":evidence_commit,
          "live_head_checked":head, "source":source, "archive_sha256":sha(archive),
          "archive_bytes":len(archive), "outer_manifest_files":len(files), "inner_manifest_files":len(inner),
          "source_bindings_verified":len(pins["bindings"]), "source_restored":True,
          "readiness":readiness["summary"], "independent_frozen_audit":"FAIL_ORDINARY_INVENTORY",
          "prior_transport":"UNKNOWN", "prior_receipt":"UNKNOWN",
          "recovery_download_invocations":1, "recovery_receiving_invocations":1,
          "frozen_receiver_rejection_preserved":True, "qualification_successful":False, "admitted":False}
assert not args.output.exists()
args.output.write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
