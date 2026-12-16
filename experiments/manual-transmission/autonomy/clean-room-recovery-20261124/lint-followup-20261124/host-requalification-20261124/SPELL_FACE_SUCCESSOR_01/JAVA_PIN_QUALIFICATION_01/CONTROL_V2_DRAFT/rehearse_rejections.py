"""Fail-closed synthetic checks through the versioned qualifier entry point."""
from pathlib import Path
import copy
import json
import os
import runpy
import shutil
import subprocess
import tempfile
import rehearse_entrypoint as r


def main():
    assert not r.EVIDENCE.exists()
    original_git, original_raw = r.verifier.git, r.verifier.raw
    initial, template, files = r.fixture()
    workflow = files['CI_ACTIVATION_V2.yml']
    variants = [
        ('wrong_workflow', 'v2 exact workflow bytes'),
        ('mismatched_run', 'v2 actual hosted environment'),
        ('stale_run_number', 'v2 actual hosted environment'),
        ('spent_allowance', 'v2 preserved successor record hosted_activations'),
        ('boolean_allowance', 'v2 strict reservation counter types'),
        ('old_attempt_identity', 'v2 exclusive attempt identity'),
        ('changed_rehearsal_binding', 'v2 exact rehearsed control bytes'),
        ('altered_historical_attempt', 'v2 exact historical ledger spell_face_successor'),
        ('altered_successor_history', 'v2 preserved successor record entrypoint_control'),
        ('altered_source_freeze', 'v2 exact historical source freeze'),
        ('replayed_attempt', 'v2 actual hosted environment'),
        ('mismatched_job', 'v2 original provider job discovery'),
    ]
    results=[]
    for name, expected in variants:
        current=copy.deepcopy(initial);envelope=copy.deepcopy(template);q=envelope['qualification']
        if name=='spent_allowance':current['java_pin_qualification_01']['hosted_activations']=1
        if name=='boolean_allowance':current['java_pin_qualification_01']['hosted_activations_authorized']=True
        if name=='old_attempt_identity':envelope['java_pin_qualification']['attempt_id']=r.verifier.HOST_EPOCH+'/spell-face-ci-01'
        if name=='changed_rehearsal_binding':current['java_pin_qualification_01']['control_v2_rehearsal']['control_sha256']['qualify_v2.py']='0'*64
        if name=='altered_historical_attempt':current['spell_face_successor']['hosted_activations']=0
        if name=='altered_successor_history':current['java_pin_qualification_01']['entrypoint_control']='synthetic-forged-history'
        def raw(ref,path):
            if ref==r.FIRST and path==r.verifier.HOST_NAMESPACE+'/CURRENT.json':return json.dumps(current).encode()
            if ref==r.FIRST and path==r.verifier.HOST_NAMESPACE+'/SPELL_FACE_SUCCESSOR_01/SOURCE_FREEZE_SUCCESSOR.json' and name=='altered_source_freeze':
                return (r.ROOT/path).read_bytes()+b' '
            if ref in (r.FIRST,r.VALIDATION) and path.startswith(r.authority.CONTROL_DIR+'/'):
                return files[path.rsplit('/',1)[1]]
            if ref in (r.EVENT,r.VALIDATION) and path==r.authority.EXPECTED_WORKFLOW:
                return b'SYNTHETIC WRONG WORKFLOW' if name=='wrong_workflow' and ref==r.EVENT else workflow
            if ref==r.FIRST and path in (r.authority.EXPECTED_WORKFLOW,'.github/workflows/manual-candidate02-java-preflight-20261207.yml'):
                return original_raw(r.authority.BASELINE,path)
            if ref==r.FIRST and path.startswith(r.verifier.HOST_NAMESPACE+'/'):return (r.ROOT/path).read_bytes()
            return original_raw(ref,path)
        def git(*args):
            special={('merge-base','--is-ancestor',r.authority.SOURCE,r.FIRST):'',
                ('diff','--name-only',r.authority.SOURCE,r.FIRST):r.verifier.HOST_NAMESPACE+'/CURRENT.json',
                ('show','-s','--format=%P',r.EVENT):r.FIRST+' '+r.VALIDATION,
                ('show','-s','--format=%P',r.VALIDATION):r.authority.SOURCE,
                ('diff','--name-only',r.authority.SOURCE,r.VALIDATION):'\n'.join([r.authority.EXPECTED_WORKFLOW]+[r.authority.CONTROL_DIR+'/'+n for n in r.authority.CONTROL_FILES]),
                ('diff','--name-only',r.FIRST,r.EVENT):r.authority.EXPECTED_WORKFLOW,
                ('rev-parse',r.VALIDATION+'^{tree}'):q['validation_tree'],
                ('rev-parse',r.EVENT+':'+r.authority.EXPECTED_WORKFLOW):q['workflow_blob'],
                ('rev-parse','HEAD'):r.VALIDATION}
            for n in r.authority.CONTROL_FILES:special[('rev-parse',r.FIRST+':'+r.authority.CONTROL_DIR+'/'+n)]=q['control_files'][n]['blob']
            return special[args] if args in special else original_git(*args)
        r.verifier.raw=raw;r.verifier.git=git
        with tempfile.TemporaryDirectory(prefix='manual-v2-reject-') as location:
            tmp=Path(location);r.readiness(tmp,envelope,files)
            job=tmp/'manual-host-requalification-runtime/GITHUB_JOB_DISCOVERY.json'
            if name=='mismatched_job':
                data=json.loads(job.read_text());data['jobs'][0]['id']+=1;r.stamp(job,data)
            os.environ.update(RUNNER_TEMP=str(tmp),GITHUB_ACTIONS='true',GITHUB_REPOSITORY='GodaPupa/argentum-batshit-test',
                GITHUB_REF='refs/heads/'+r.verifier.CLEAN_BRANCH,GITHUB_EVENT_NAME='push',GITHUB_SHA=r.EVENT,
                GITHUB_RUN_ID=('49999999998' if name=='mismatched_run' else r.RUN),
                GITHUB_RUN_ATTEMPT=('2' if name=='replayed_attempt' else '1'),
                GITHUB_RUN_NUMBER=('2' if name=='stale_run_number' else '3'),GITHUB_JOB='verify')
            old_run=subprocess.run
            def trap(argv,*args,**kwargs):
                if isinstance(argv,(list,tuple)) and argv and argv[0]=='scripts/gradle-locked':
                    raise AssertionError('unexpected behavioral command')
                return old_run(argv,*args,**kwargs)
            subprocess.run=trap
            try:
                try:runpy.run_path(str(r.HERE/'qualify_v2.py'),run_name='__main__')
                except ValueError as exc:assert str(exc)==expected,(name,str(exc))
                else:raise AssertionError(name+' unexpectedly accepted')
            finally:subprocess.run=old_run
            assert r.EVIDENCE.is_dir() and not (r.EVIDENCE/'COMMANDS.json').exists()
            restored=json.loads((r.EVIDENCE/'RESTORATION.json').read_text())
            assert restored['exact_normal_bytes'] is True and len(restored['bindings'])==381
            shutil.rmtree(r.EVIDENCE)
            results.append(dict(case=name,expected_rejection=expected,passed=True,build_commands=0))
            print(name,'REJECT',expected,flush=True)
    assert not subprocess.check_output(['git','diff','--name-only'],cwd=r.ROOT).strip()
    print(json.dumps(dict(state='SYNTHETIC_ENTRY_REJECTIONS_PASS',results=results,formal_runs=0),indent=2))


if __name__=='__main__':main()
