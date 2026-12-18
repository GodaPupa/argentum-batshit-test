"""Pure prospective freeze and ledger transitions; never writes refs or dispatches.

Callers must independently reconcile current Actions/provider state, use a
fresh compare-and-swap to publish a reservation, and read it back. Nothing in
this module creates a commit, claims an allowance, or starts a workflow.
"""
from pathlib import Path
import copy
import hashlib
import json
import subprocess
import authority_v2 as a

NAMESPACE=('experiments/manual-transmission/autonomy/clean-room-recovery-20261124/'
           'lint-followup-20261124/host-requalification-20261124')
CURRENT=NAMESPACE+'/CURRENT.json'
SOURCE_FREEZE=NAMESPACE+'/SPELL_FACE_SUCCESSOR_01/SOURCE_FREEZE_SUCCESSOR.json'
REPOSITORY='GodaPupa/argentum-batshit-test'
BRANCH='manual-transmission/clean-room-recovery-20261124'


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(data):return hashlib.sha256(data).hexdigest()


def git(repo,*args):return subprocess.check_output(['git',*args],cwd=repo).decode().strip()


def raw(repo,ref,path):return subprocess.check_output(['git','show',ref+':'+path],cwd=repo)


def freeze(repo,validation):
    """Derive exact bindings from an immutable, prospective validation object."""
    repo=Path(repo).resolve()
    need(git(repo,'show','-s','--format=%P',validation)==a.SOURCE,'validation has exact source parent')
    names=set(git(repo,'diff','--name-only',a.SOURCE,validation).splitlines())
    need(names=={a.EXPECTED_WORKFLOW}|{a.CONTROL_DIR+'/'+n for n in a.CONTROL_FILES},'exact versioned validation paths')
    control={}
    for name in a.CONTROL_FILES:
        path=a.CONTROL_DIR+'/'+name; data=raw(repo,validation,path)
        need((repo/path).is_file() and not (repo/path).is_symlink() and (repo/path).read_bytes()==data,
             'validation/worktree control mismatch '+name)
        control[name]=dict(sha256=sha(data),blob=git(repo,'rev-parse',validation+':'+path))
    workflow=raw(repo,validation,a.EXPECTED_WORKFLOW)
    need(workflow==raw(repo,validation,a.CONTROL_DIR+'/CI_ACTIVATION_V2.yml'),'exact validation workflow copy')
    frozen=raw(repo,a.BASELINE,SOURCE_FREEZE)
    need((repo/SOURCE_FREEZE).read_bytes()==frozen,'historical source freeze remains exact')
    q=json.loads(frozen)['qualification']
    need(set(q)==a.FROZEN_BASE_KEYS and q['source']==a.SOURCE and q['source_tree']==a.SOURCE_TREE and
         q['candidate_pins_blob']==a.PINS_BLOB and q['binding_count']==381 and q['candidate_index']=='02',
         'exact Candidate 02 source freeze')
    q.update(validation=validation,validation_tree=git(repo,'rev-parse',validation+'^{tree}'),
        workflow_path=a.EXPECTED_WORKFLOW,workflow_blob=git(repo,'rev-parse',validation+':'+a.EXPECTED_WORKFLOW),
        workflow_sha256=sha(workflow),source_freeze_sha256=sha(frozen),run_number=3,control_files=control,
        readiness_contract_sha256=control['READINESS_CONTRACT_V2.json']['sha256'],
        readiness_helper_sha256=control['hosted_runtime_v2.py']['sha256'])
    return q


def reserve(repo,current,q):
    """Return a reservation proposal; this is not a publication or activation."""
    repo=Path(repo).resolve();result=copy.deepcopy(current);before=copy.deepcopy(result['spell_face_successor']);new=result['java_pin_qualification_01']
    need(new['state']=='CONTROL_V2_REHEARSED_NOT_RESERVED' and
         type(new['hosted_activations_authorized']) is int and new['hosted_activations_authorized']==1 and
         type(new['hosted_activations']) is int and new['hosted_activations']==0 and
         type(new['qualification_starts']) is int and new['qualification_starts']==0,
         'unspent separately authorized allowance')
    need(result['owner']==result['lease']['owner']=='manual-host-requalification-foreground-20261124' and
         result['lease']['sole_source_writer'] is True and result['lease']['scheduled_executor_enabled'] is False and
         result['admitted'] is False and result['safeguards']['phase2_games']==result['safeguards']['phase2_seeds']==0,
         'sole owner and safeguards')
    historical=json.loads(raw(repo,a.BASELINE,CURRENT))
    need(set(result)==set(historical),'historical ledger schema unchanged')
    for key in set(historical)-{'java_pin_qualification_01','updated_utc'}:
        need(result[key]==historical[key],'exact historical ledger unchanged '+key)
    prior_new=historical['java_pin_qualification_01']
    need(set(new)==set(prior_new)|{'control_v2_rehearsal'},'exact rehearsed successor fields')
    for key in set(prior_new)-{'state','positive_entrypoint_acceptance','next'}:
        need(new[key]==prior_new[key],'previous successor record unchanged '+key)
    for key in ('owner','lease','attempts','prior_consumed_attempts','artifact_recovery_01',
                'safeguards','spell_face_successor','java_preflight_01'):
        need(result[key]==historical[key],'historical ledger unchanged '+key)
    need(q['source']==a.SOURCE and q['source_tree']==a.SOURCE_TREE and q['candidate_pins_blob']==a.PINS_BLOB and
         type(q['run_number']) is int and q['run_number']==3 and set(q['control_files'])==set(a.CONTROL_FILES),
         'prospective exact frozen source and controls')
    need(freeze(repo,q['validation'])==q,'independently derived immutable validation freeze')
    rehearsal=new['control_v2_rehearsal']
    need(rehearsal['state']=='PASS' and rehearsal['synthetic_only'] is True and
         type(rehearsal['formal_runs']) is int and rehearsal['formal_runs']==0 and rehearsal['control_sha256']==
         {name:q['control_files'][name]['sha256'] for name in a.CONTROL_FILES},
         'exact independently rehearsed control bytes')
    new.update(state='QUALIFICATION_RESERVED',hosted_activation_reservations=1,attempt_id=a.EXPECTED_ID,
               source_freeze=copy.deepcopy(q))
    need(result['spell_face_successor']==before,'historical attempt unchanged')
    return result


def observe_activation(repo,current,event,provider_run,provider_job):
    """Return a provider-bound activation observation; caller must publish by CAS."""
    repo=Path(repo).resolve();result=copy.deepcopy(current);new=result['java_pin_qualification_01'];q=new['source_freeze']
    need(new['state']=='QUALIFICATION_RESERVED' and new['hosted_activations']==0 and
         new['qualification_starts']==0 and new['hosted_activation_reservations']==1,'unspent reservation')
    parents=git(repo,'show','-s','--format=%P',event).split();need(len(parents)==2 and parents[1]==q['validation'],'ordered event parents')
    first=parents[0];need(json.loads(raw(repo,first,CURRENT))==current,'exact immutable reservation')
    need(git(repo,'diff','--name-only',first,event)==a.EXPECTED_WORKFLOW and
         git(repo,'rev-parse',event+':'+a.EXPECTED_WORKFLOW)==q['workflow_blob'], 'exact event workflow')
    need(type(provider_run['id']) is int and provider_run['id']>0 and
         provider_run['id'] not in (45695073375,47622653167,48003110102) and provider_run['run_number']==3 and
         type(provider_run['run_number']) is int and type(provider_run['run_attempt']) is int and
         provider_run['run_attempt']==1 and provider_run['repository']['full_name']==REPOSITORY and
         provider_run['head_branch']==BRANCH and provider_run['head_sha']==event and
         provider_run['event']=='push' and provider_run['path']==a.EXPECTED_WORKFLOW and
         provider_run['status'] in ('queued','in_progress','completed'), 'exact provider run')
    need(type(provider_job['id']) is int and provider_job['id']>0 and provider_job['run_id']==provider_run['id'] and
         provider_job['head_sha']==event and provider_job['name']=='verify' and
         provider_job['status'] in ('queued','in_progress','completed') and
         'ubuntu-24.04' in provider_job['labels'] and 'self-hosted' not in provider_job['labels'], 'exact provider job')
    new.update(state='ACTIVATION_OBSERVED',hosted_activations=1,qualification_starts=None,
               activation=dict(event=event,first_parent=first,run_id=provider_run['id'],job_id=provider_job['id'],
                               run_number=3,attempt=1,workflow_path=a.EXPECTED_WORKFLOW))
    return result
