"""Synthetic successful-command binding only; raw qualification audit is stubbed.

This is not a qualification, raw-report audit, receipt, or hosted result. It
exercises the real readiness auditor and the two versioned command checks.
"""
from pathlib import Path
import copy
import importlib.util
import json
import tempfile
import types
import receive_v2 as receiver
import immutable_readback_v2 as readback
import rehearse_entrypoint as r
import synthetic_git_fixture as fixture


def main():
    f=fixture.create();e=f['envelope'];q=f['qualification'];r.EVENT=f['event'];r.RUN=fixture.RUN;r.JOB=fixture.JOB
    with tempfile.TemporaryDirectory(prefix='manual-v2-command-') as location:
        tmp=Path(location);r.readiness(tmp,e,f['files']);runtime=tmp/'manual-host-requalification-runtime'
        helper=tmp/'manual-host-requalification-tools/hosted_runtime.py'
        spec=importlib.util.spec_from_file_location('_synthetic_command_helper',helper);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        contract=json.loads((runtime/'READINESS_CONTRACT.json').read_bytes());proof=module.audit_readiness(runtime,contract,e)
        started='2026-11-25T20:00:04+00:00';ended='2026-11-25T20:00:05+00:00'
        hosted=dict(schema='manual-transmission/hosted-run/v1',**module.bindings(e),
            state='HOSTED_QUALIFICATION_PASS_ORIGINAL_RECEIVING_REQUIRED',readiness_sequences_started=1,
            readiness_sequences_completed=1,qualification_starts=1,qualification_completed=1,qualification_returncode=0,
            readiness_ended_utc='2026-11-25T20:00:03+00:00',qualification_started_utc=started,qualification_ended_utc=ended,
            qualification_host_settings_sha256=proof['host_settings_sha256'],host_settings_unchanged=True,
            source_restored=True,source_bindings_verified=381,admitted=False)
        r.stamp(runtime/'HOSTED_RUN.json',hosted)
        command=dict(argv=['python3',str(r.ROOT/receiver.CONTROL_DIR/'qualify_v2.py')],cwd=str(r.ROOT),
            returncode=0,timed_out=False,started_utc=started,ended_utc=ended)
        r.stamp(runtime/'QUALIFICATION_COMMAND.json',command)
        meta=dict(source=receiver.SOURCE,source_tree=receiver.SOURCE_TREE,validation=f['validation'],event=f['event'],
                  run_id=int(fixture.RUN),job_id=fixture.JOB)
        receiver._CONTEXT=e;receiver._READINESS_MODULE=module;receiver._READINESS_CONTRACT=contract
        receiver._PINS=json.loads((r.ROOT/r.RECORD/'CANDIDATE_PINS.json').read_bytes())
        receiver._BASE=types.SimpleNamespace(independent_audit=lambda *_:dict(state='SYNTHETIC_RAW_AUDIT_STUB'))
        assert receiver.independent_audit(runtime,meta)==dict(state='SYNTHETIC_RAW_AUDIT_STUB')
        original_proof=copy.deepcopy(receiver._RUNTIME_PROOF)
        args=types.SimpleNamespace(repo=r.ROOT,receipt_commit='e'*40,directory=readback.DIRECTORY,expected_live_head='e'*40)
        reader=readback.Reader(args);reader.evidence=runtime;reader.meta=meta;reader.expected_envelope=e;reader.q=q
        reader.readiness_contract=contract;reader.readiness_contract_bytes=(runtime/'READINESS_CONTRACT.json').read_bytes()
        reader.readiness_helper=helper.read_bytes();reader.pins=receiver._PINS;reader.qualification_starts=1
        reader.claim_runtime_counts=dict(readiness_started=None,readiness_completed=None,qualification_started=None,qualification_completed=None)
        reader.published_runtime_counts=dict(readiness_started=1,readiness_completed=1,qualification_started=1,qualification_completed=1)
        reader.receipt=dict(state=readback.PASS);reader.hosted_receipt=dict(runtime=original_proof)
        hashes=lambda:{p.relative_to(runtime).as_posix():r.sha(p.read_bytes()) for p in runtime.rglob('*') if p.is_file()}
        reader.zip_hashes=hashes();assert reader.hosted_runtime()
        bad=copy.deepcopy(command);bad['argv']=['python3',str(r.ROOT/r.RECORD/'qualify.py')]
        r.stamp(runtime/'QUALIFICATION_COMMAND.json',bad)
        try:receiver.independent_audit(runtime,meta)
        except ValueError as exc:assert 'qualifier command' in str(exc)
        else:raise AssertionError('receiver accepted historical qualifier command')
        reader.zip_hashes=hashes()
        try:reader.hosted_runtime()
        except ValueError as exc:assert 'qualifier command' in str(exc)
        else:raise AssertionError('readback accepted historical qualifier command')
    print(json.dumps(dict(state='SYNTHETIC_COMMAND_BINDING_PASS',versioned_command='ACCEPTED',
        historical_command='REJECTED_BY_RECEIVER_AND_READBACK',readiness='SYNTHETIC_REAL_AUDITOR',
        raw_qualification_audit='STUBBED_NOT_EVIDENCE',hosted_qualification_pass=False,formal_runs=0),indent=2))


if __name__=='__main__':main()
