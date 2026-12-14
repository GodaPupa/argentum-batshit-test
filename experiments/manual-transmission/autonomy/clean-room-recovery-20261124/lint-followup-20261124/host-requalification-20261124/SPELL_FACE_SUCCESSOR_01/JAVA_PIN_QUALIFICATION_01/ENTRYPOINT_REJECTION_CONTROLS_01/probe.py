"""Audit-only rejection probes of the actual frozen qualifier entry point.

Both synthetic envelopes are provably rejected before any build/test gate.
These probes do not constitute a formal qualification attempt.
"""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[9]
RECORD = Path('experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114')
CONTROL = Path(__file__).resolve().parent
LEDGER = ROOT / 'experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/CURRENT.json'
EVIDENCE = ROOT / 'manual-surge-bushwhacker-evidence'
SOURCE = 'dd29030c432e91018c88e693823a7bb46684d224'
HEAD = 'bbce6ce70c85681af786c8c9810b91e79b99058c'
EPOCH = 'manual-host-requalification-20261124-01'
BRANCH = 'manual-transmission/clean-room-recovery-20261124'


def main():
    assert (ROOT / RECORD / 'qualify.py').is_file()
    assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == HEAD
    assert not EVIDENCE.exists()
    assert not subprocess.check_output(['git', 'diff', '--name-only'], cwd=ROOT).strip()
    cur = json.loads(LEDGER.read_text())
    assert cur['java_pin_qualification_01']['hosted_activations'] == 0
    assert cur['spell_face_successor']['hosted_activations'] == 1
    pins = json.loads((ROOT / RECORD / 'CANDIDATE_PINS.json').read_text())
    verifier = (ROOT / RECORD / 'verify_dispatch.py').read_bytes()
    assert pins['bindings'][str(RECORD / 'verify_dispatch.py')] == {
        'sha256': hashlib.sha256(verifier).hexdigest(), 'bytes': len(verifier)}
    common = dict(source=SOURCE, qualification=cur['spell_face_successor']['source_freeze'],
                  grant={}, first_parent=HEAD, validation=cur['spell_face_successor']['source_freeze']['validation'],
                  event='0' * 40, run='99999999999', job_id=99999999999, attempt=1)
    cases = [
        ('new_attempt_identity', EPOCH + '/java-pin-ci-01', 'spell-face authority identity'),
        ('historical_identity_current_ledger', EPOCH + '/spell-face-ci-01', 'spell-face reserved before admission'),
    ]
    results = []
    for name, attempt_id, expected in cases:
        envelope = dict(common, spell_face_successor=dict(recovery_id=EPOCH, branch=BRANCH,
                         attempt=1, attempt_id=attempt_id, candidate_index='02'))
        destination = CONTROL / name
        assert not destination.exists()
        destination.mkdir()
        (destination / 'SYNTHETIC_ENVELOPE.json').write_text(json.dumps(envelope, indent=2) + '\n')
        with tempfile.TemporaryDirectory(prefix='manual-identity-probe-') as tmp:
            Path(tmp, 'RECOVERY_EVENT.json').write_text(json.dumps(envelope) + '\n')
            env = dict(os.environ, RUNNER_TEMP=tmp, PYTHONDONTWRITEBYTECODE='1')
            argv = [sys.executable, str(ROOT / RECORD / 'qualify.py')]
            proc = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, timeout=180)
        (destination / 'STDOUT.txt').write_bytes(proc.stdout)
        (destination / 'STDERR.txt').write_bytes(proc.stderr)
        assert EVIDENCE.is_dir()
        shutil.move(str(EVIDENCE), str(destination / 'QUALIFIER_CONTROL_OUTPUT'))
        raw = destination / 'QUALIFIER_CONTROL_OUTPUT'
        failure = (raw / 'FAILURE.txt').read_text()
        assert proc.returncode != 0 and 'ValueError: ' + expected in failure, failure
        assert not (raw / 'COMMANDS.json').exists() and not (raw / 'COMPILE_FIRST.json').exists()
        restoration = json.loads((raw / 'RESTORATION.json').read_text())
        assert restoration['exact_normal_bytes'] is True and len(restoration['bindings']) == 381
        assert not subprocess.check_output(['git', 'diff', '--name-only'], cwd=ROOT).strip()
        results.append(dict(case=name, synthetic=True, argv=argv, exit_code=proc.returncode,
                            rejected_at=expected, build_or_test_commands=0,
                            exact_source_restoration=True, bindings=381))
    (CONTROL / 'RESULTS.json').write_text(json.dumps(dict(state='ACTUAL_ENTRYPOINT_REJECTS_BOTH_INPUTS',
        cases=results, positive_successor_acceptance='NOT_IMPLEMENTED', formal_attempts_started=0), indent=2) + '\n')
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
