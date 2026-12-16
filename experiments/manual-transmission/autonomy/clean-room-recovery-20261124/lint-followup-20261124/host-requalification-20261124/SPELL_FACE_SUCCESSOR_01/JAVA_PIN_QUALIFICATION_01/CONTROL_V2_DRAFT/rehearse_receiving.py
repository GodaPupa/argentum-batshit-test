"""Synthetic receipt/readback rehearsal using unreferenced local Git objects.

The fabricated archive describes a setup failure, not a passing qualification.
The readback's final remote-ref observation is simulated and labeled below.
No ref, provider artifact, hosted run, download, or actual receipt is created.
"""
from pathlib import Path
import copy
import hashlib
import io
import json
import subprocess
import tempfile
import types
import zipfile
import receipt_ledger_v2 as ledger
import qualification_ledger_v2 as qualification_ledger
import receive_v2 as receiver
import immutable_readback_v2 as readback
import synthetic_git_fixture as fixture


def sha(b):return hashlib.sha256(b).hexdigest()


def synthetic_zip(f):
    hosted=dict(schema='manual-transmission/hosted-run/v1',state='ACTIVATION_OR_SETUP_FAILED_ORIGINAL_RUNTIME_EVIDENCE_PRESERVED',
        selected_plan='B_HOSTED_ONCE',execution_environment='github_hosted',local_pass=False,event=f['event'],
        run_id=int(fixture.RUN),job_id=fixture.JOB,source=receiver.SOURCE,source_tree=receiver.SOURCE_TREE,
        validation=f['validation'],readiness_sequences_started=0,readiness_sequences_completed=0,
        qualification_starts=0,qualification_completed=0,admitted=False)
    members={'HOSTED_RUN.json':fixture.as_bytes(hosted),'RECOVERY_EVENT.json':fixture.as_bytes(f['envelope']),
             'READINESS_CONTRACT.json':f['files']['READINESS_CONTRACT_V2.json']}
    manifest={name:sha(data) for name,data in members.items()};members['MANIFEST.json']=fixture.as_bytes(manifest)
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        for name,data in members.items():archive.writestr(name,data)
    return out.getvalue()


def main():
    f=fixture.create();q=f['qualification'];archive=synthetic_zip(f);run_id=int(fixture.RUN);job_id=fixture.JOB;artifact_id=299999999999
    meta=dict(repository=receiver.REPOSITORY,branch=receiver.BRANCH,epoch=receiver.EPOCH,candidate_index='02',
        event=f['event'],source=receiver.SOURCE,source_tree=receiver.SOURCE_TREE,validation=f['validation'],
        validation_tree=q['validation_tree'],workflow_blob=q['workflow_blob'],workflow_sha256=q['workflow_sha256'],
        protocol_blob=receiver.PROTOCOL_BLOB,candidate_pins_blob=receiver.PINS_BLOB,run_id=run_id,job_id=job_id,
        artifact_id=artifact_id,artifact_name=receiver.ARTIFACT_PREFIX+str(run_id),artifact_digest='sha256:'+sha(archive),
        artifact_size=len(archive),attempt=1,run_number=3,status='completed',job_status='completed',conclusion='failure',
        job_conclusion='failure',already_received=False,fresh_reconciliation=True,sole_writer=True,automation_disabled=True,
        first_parent=f['first'],workflow_path=receiver.WORKFLOW,recovery_id=receiver.EPOCH,charter_commit=receiver.CHARTER_COMMIT,
        charter_blob=receiver.CHARTER_BLOB,charter_sha256=receiver.CHARTER_SHA256,lane='ci',attempt_id=fixture.a.EXPECTED_ID,
        prior_receipt_count=0,selected_plan='B_HOSTED_ONCE',execution_environment='github_hosted',local_pass=False)
    assert set(meta)==receiver.META_KEYS
    receiver.configure(fixture.ROOT)
    receiver.envelope_scope_check(meta,copy.deepcopy(meta))
    receiver_rejections=[]
    for key,value in [('run_id',run_id+1),('job_id',job_id+1),('workflow_blob','f'*40),
                      ('artifact_digest','sha256:'+'f'*64),('run_number',2),
                      ('attempt_id',receiver.EPOCH+'/spell-face-ci-01')]:
        bad=copy.deepcopy(meta);bad[key]=value
        try:receiver.envelope_scope_check(bad,meta)
        except ValueError:receiver_rejections.append(key)
        else:raise AssertionError('receiver accepted mismatched '+key)
    provider_run=dict(id=run_id,run_attempt=1,run_number=3,repository=dict(full_name=receiver.REPOSITORY,id=1361473449),
        head_branch=receiver.BRANCH,head_sha=f['event'],event='push',path=receiver.WORKFLOW,status='completed',conclusion='failure')
    provider_job=dict(id=job_id,run_id=run_id,head_sha=f['event'],name='verify',status='completed',
                      conclusion='failure',labels=['ubuntu-24.04'])
    current=qualification_ledger.observe_activation(fixture.ROOT,f['current'],f['event'],provider_run,provider_job)
    assert current['java_pin_qualification_01']['qualification_starts'] is None
    try:qualification_ledger.observe_activation(fixture.ROOT,current,f['event'],provider_run,provider_job)
    except ValueError:pass
    else:raise AssertionError('synthetic activation replay accepted')
    wrong_run=copy.deepcopy(provider_run);wrong_run['head_sha']='f'*40
    try:qualification_ledger.observe_activation(fixture.ROOT,f['current'],f['event'],wrong_run,provider_job)
    except ValueError:pass
    else:raise AssertionError('synthetic mismatched activation accepted')
    claim=ledger.evolve(current,'reserve',metadata=meta)
    ledger_rejections=[]
    for case,source,action,values in [
        ('duplicate_receipt_reservation',claim,'reserve',dict(metadata=meta)),
        ('stale_run_number',current,'reserve',dict(metadata=dict(meta,run_number=2))),
        ('wrong_attempt',current,'reserve',dict(metadata=dict(meta,attempt_id=receiver.EPOCH+'/spell-face-ci-01'))),
        ('wrong_event',current,'reserve',dict(metadata=dict(meta,event='f'*40)))]:
        try:ledger.evolve(source,action,**values)
        except ValueError:ledger_rejections.append(case)
        else:raise AssertionError('receipt ledger accepted '+case)
    observed={
      'EXPECTED.json':fixture.as_bytes(meta),
      'GITHUB_RUN.json':fixture.as_bytes(provider_run),
      'GITHUB_JOB.json':fixture.as_bytes(provider_job),
      'GITHUB_ARTIFACT.json':fixture.as_bytes(dict(id=artifact_id,size_in_bytes=len(archive),name=meta['artifact_name'],
          digest=meta['artifact_digest'],expired=False,workflow_run=dict(id=run_id,head_sha=f['event'],head_branch=receiver.BRANCH,repository_id=1361473449))),
    }
    with tempfile.TemporaryDirectory(prefix='manual-v2-receiving-') as tmp:
        tmp=Path(tmp);index=tmp/'index'
        claim_files={fixture.CURRENT:fixture.as_bytes(claim)}
        claim_files.update({readback.PLAN_DIRECTORY+'/'+k:v for k,v in observed.items()})
        claim_tree=fixture.write_tree(f['event'],claim_files,index);claim_commit=fixture.commit(claim_tree,[f['event']],'synthetic download claim')
        archive_path=tmp/'synthetic-original.zip';archive_path.write_bytes(archive);dest=tmp/'received'
        result=receiver.receive(archive_path,meta,copy.deepcopy(meta),dest)
        assert result['state']=='FAILED_OR_INCOMPLETE_ORIGINAL_PRESERVED' and result['admitted'] is False
        assert 'setup failed before readiness' in result['blocker']
        hosted=dict(schema='manual-transmission/hosted-receiving-summary/v1',execution_environment='github_hosted',local_pass=False,
            selected_plan='B_HOSTED_ONCE',original_receiver_state=result['state'],
            original_receiver_receipt_sha256=sha((dest/'RECEIPT.json').read_bytes()),admitted=False,runtime=receiver._RUNTIME_PROOF,
            state='HOSTED_FAILED_OR_INCOMPLETE_ORIGINAL_PRESERVED')
        (dest/'HOSTED_RECEIPT.json').write_bytes(fixture.as_bytes(hosted))
        state=ledger.evolve(claim,'download_pending')
        try:ledger.evolve(state,'download_verified',archive=archive+b'x')
        except ValueError:ledger_rejections.append('wrong_archive_bytes')
        else:raise AssertionError('receipt ledger accepted wrong archive bytes')
        state=ledger.evolve(state,'download_verified',archive=archive)
        state=ledger.evolve(state,'receive_pending');state=ledger.evolve(state,'receipt_published',receipt=result,
            runtime=dict(readiness_started=0,readiness_completed=0,qualification_started=0,qualification_completed=0))
        assert state['spell_face_successor']==current['spell_face_successor']
        assert state['java_pin_qualification_01']['qualification_starts']==0 and state['java_pin_qualification_01']['qualification_completions']==0
        binding=lambda name:dict(commit=claim_commit,path=readback.PLAN_DIRECTORY+'/'+name,sha256=sha(observed[name]))
        claim_record=dict(commit=claim_commit,current_path=fixture.CURRENT,current_sha256=sha(claim_files[fixture.CURRENT]),
                          **{k:meta[k] for k in ledger.IDENTITY})
        provenance=dict(schema='manual-transmission/spell-face-receiving-provenance/v1',download_reservation=claim_record,
            expected=binding('EXPECTED.json'),api_observations={k:binding(v) for k,v in readback.API_FILES.items()},
            receiver=dict(commit=f['first'],path=readback.RECEIVER_PATH,**q['control_files']['receive_v2.py']))
        published={readback.DIRECTORY+'/'+p.name:p.read_bytes() for p in dest.iterdir() if p.is_file() and p.name!='original.zip'}
        published.update({readback.DIRECTORY+'/META.json':fixture.as_bytes(meta),
            readback.DIRECTORY+'/RECEIVING_PROVENANCE.json':fixture.as_bytes(provenance),fixture.CURRENT:fixture.as_bytes(state)})
        published.update({readback.DIRECTORY+'/'+k:v for k,v in observed.items()})
        receipt_tree=fixture.write_tree(claim_commit,published,index);receipt_commit=fixture.commit(receipt_tree,[claim_commit],'synthetic failed receipt')
        args=types.SimpleNamespace(repo=fixture.ROOT,receipt_commit=receipt_commit,directory=readback.DIRECTORY,
                                   expected_live_head=receipt_commit,remote='synthetic')
        reader=readback.Reader(args);real_git=reader.git
        def synthetic_provider(*argv):
            if argv and argv[0]=='ls-remote':return (receipt_commit+'\t'+readback.REF+'\n').encode()
            return real_git(*argv)
        reader.git=synthetic_provider
        scratch=tmp/'audit';scratch.mkdir();exit_code=reader.run(scratch)
        assert exit_code==1 and reader.report['state']=='ORIGINAL_HOSTED_FAILURE_EVIDENCE_READBACK_VERIFIED',reader.report
        assert reader.report['complete_failure_evidence_readback'] is True and reader.report['scientific_admission'] is False
        original_file=reader.file;readback_rejections=[]
        for file,key,value in [('GITHUB_JOB.json','id',job_id+1),('GITHUB_RUN.json','run_number',2),
                               ('GITHUB_ARTIFACT.json','digest','sha256:'+'f'*64)]:
            wrong=json.loads(observed[file]);wrong[key]=value
            reader.file=lambda name:fixture.as_bytes(wrong) if name==file else original_file(name)
            try:reader.api()
            except ValueError:readback_rejections.append(file+':'+key)
            else:raise AssertionError('readback accepted mismatch '+file+':'+key)
    print(json.dumps(dict(state='SYNTHETIC_RECEIPT_AND_READBACK_PASS',synthetic_failed_archive=True,
        receiver_state=result['state'],readback_state=reader.report['state'],receiver_rejections=receiver_rejections,
        readback_rejections=readback_rejections,ledger_rejections=ledger_rejections,
        activation_replay='REJECTED',activation_wrong_run='REJECTED',
        remote_observation='SYNTHETIC',hosted_qualification_pass=False,
        actual_downloads=0,actual_receives=0,refs_updated=0,formal_runs=0),indent=2))


if __name__=='__main__':main()
