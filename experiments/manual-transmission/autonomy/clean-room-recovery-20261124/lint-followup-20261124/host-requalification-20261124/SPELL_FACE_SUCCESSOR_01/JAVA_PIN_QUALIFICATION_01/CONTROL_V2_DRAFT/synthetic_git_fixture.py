"""Create unreferenced synthetic Git objects for control rehearsals only.

No ref is created or updated. These objects are not a real reservation, event,
provider observation, artifact, or qualification attempt and must never be pushed.
"""
from pathlib import Path
import copy
import hashlib
import json
import os
import subprocess
import tempfile
import authority_v2 as a
import qualification_ledger_v2 as qualification_ledger

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'.git').exists())
NAMESPACE='experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124'
SOURCE_FREEZE=NAMESPACE+'/SPELL_FACE_SUCCESSOR_01/SOURCE_FREEZE_SUCCESSOR.json'
CURRENT=NAMESPACE+'/CURRENT.json'
RUN='49999999999';JOB=199999999999


def sha(b):return hashlib.sha256(b).hexdigest()


def git(*args,inp=None,index=None):
    env=dict(os.environ)
    if index is not None:env['GIT_INDEX_FILE']=str(index)
    return subprocess.check_output(['git',*args],cwd=ROOT,env=env,input=inp).decode().strip()


def as_bytes(obj):return (json.dumps(obj,indent=2)+'\n').encode()


def write_tree(parent,files,index):
    if index.exists():index.unlink()
    git('read-tree',parent,index=index)
    for path,data in files.items():
        oid=git('hash-object','-w','--stdin',inp=data)
        git('update-index','--add','--cacheinfo','100644',oid,path,index=index)
    return git('write-tree',index=index)


def commit(tree,parents,label):
    argv=['commit-tree',tree]
    for parent in parents:argv+=['-p',parent]
    return git(*argv,inp=('SYNTHETIC REHEARSAL ONLY - NEVER ACTIVATE: '+label+'\n').encode())


def create():
    head=git('rev-parse','HEAD')
    assert git('merge-base','--is-ancestor',a.BASELINE,head)==''
    files={name:(HERE/name).read_bytes() for name in a.CONTROL_FILES}
    control_entries={name:dict(sha256=sha(data),blob=git('hash-object','-w','--stdin',inp=data)) for name,data in files.items()}
    with tempfile.TemporaryDirectory(prefix='manual-synthetic-git-index-') as tmp:
        index=Path(tmp)/'index'
        validation_files={a.CONTROL_DIR+'/'+name:data for name,data in files.items()}
        validation_files[a.EXPECTED_WORKFLOW]=files['CI_ACTIVATION_V2.yml']
        validation_tree=write_tree(a.SOURCE,validation_files,index)
        validation=commit(validation_tree,[a.SOURCE],'validation')
        current=json.loads((ROOT/CURRENT).read_text())
        assert current['java_pin_qualification_01']['hosted_activations']==0
        assert current['spell_face_successor']['hosted_activations']==1
        q=json.loads((ROOT/SOURCE_FREEZE).read_text())['qualification']
        q.update(validation=validation,validation_tree=validation_tree,workflow_path=a.EXPECTED_WORKFLOW,
            workflow_blob=control_entries['CI_ACTIVATION_V2.yml']['blob'],
            workflow_sha256=control_entries['CI_ACTIVATION_V2.yml']['sha256'],
            source_freeze_sha256=sha((ROOT/SOURCE_FREEZE).read_bytes()),run_number=3,control_files=control_entries,
            readiness_contract_sha256=control_entries['READINESS_CONTRACT_V2.json']['sha256'],
            readiness_helper_sha256=control_entries['hosted_runtime_v2.py']['sha256'])
        assert qualification_ledger.freeze(ROOT,validation)==q
        current['java_pin_qualification_01'].update(state='CONTROL_V2_REHEARSED_NOT_RESERVED',
            control_v2_rehearsal=dict(state='PASS',synthetic_only=True,formal_runs=0,
                control_sha256={name:control_entries[name]['sha256'] for name in a.CONTROL_FILES}))
        current=qualification_ledger.reserve(ROOT,current,q)
        try:qualification_ledger.reserve(ROOT,current,q)
        except ValueError:pass
        else:raise AssertionError('synthetic duplicate reservation accepted')
        first_files={a.CONTROL_DIR+'/'+name:data for name,data in files.items()};first_files[CURRENT]=as_bytes(current)
        first_tree=write_tree(a.BASELINE,first_files,index);first=commit(first_tree,[a.BASELINE],'reservation fixture')
        event_tree=write_tree(first,{a.EXPECTED_WORKFLOW:files['CI_ACTIVATION_V2.yml']},index)
        event=commit(event_tree,[first,validation],'event fixture')
    grant=json.loads(git('show','62b95ee8f854cb9a29830832c287106ad8baaac4:experiments/manual-transmission/autonomy/CURRENT.json'))['surge_bushwhacker_production_authorization']
    envelope=dict(event=event,first_parent=first,validation=validation,source=a.SOURCE,qualification=q,grant=grant,
        run=RUN,attempt=1,job_id=JOB,local_execution=False,
        java_pin_qualification=dict(recovery_id='manual-host-requalification-20261124-01',
            branch='manual-transmission/clean-room-recovery-20261124',attempt=1,attempt_id=a.EXPECTED_ID,candidate_index='02'))
    return dict(first=first,validation=validation,event=event,qualification=q,current=current,envelope=envelope,files=files)
