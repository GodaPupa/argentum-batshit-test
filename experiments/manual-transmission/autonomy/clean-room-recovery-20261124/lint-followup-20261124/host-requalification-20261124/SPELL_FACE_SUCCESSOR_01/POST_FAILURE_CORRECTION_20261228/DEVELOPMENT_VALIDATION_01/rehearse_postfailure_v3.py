"""Synthetic objects and provider inputs only; never create refs or execute builds."""
from pathlib import Path
import contextlib,copy,hashlib,io,json,os,runpy,shutil,subprocess,sys,tempfile
root=next(p for p in Path(__file__).resolve().parents if (p/'.git').exists())
post=root/'experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/SPELL_FACE_SUCCESSOR_01/POST_FAILURE_CORRECTION_20261228'
control=post/'CONTROL_V3_DRAFT'
sys.dont_write_bytecode=True
sys.path.insert(0,str(control))
import authority_v3 as a, verify_dispatch_v3 as v, qualification_ledger_v3 as ledger

def sha(b):return hashlib.sha256(b).hexdigest()
def encoded(o):return (json.dumps(o,indent=2)+'\n').encode()
def git(*args,inp=None,index=None):
 env=dict(os.environ,GIT_AUTHOR_NAME='Synthetic rehearsal',GIT_AUTHOR_EMAIL='synthetic@invalid',GIT_COMMITTER_NAME='Synthetic rehearsal',GIT_COMMITTER_EMAIL='synthetic@invalid')
 if index:env['GIT_INDEX_FILE']=str(index)
 return subprocess.check_output(['git',*args],cwd=root,input=inp,env=env).decode().strip()
def write_tree(parent,files,index):
 if index.exists():index.unlink()
 git('read-tree',parent,index=index)
 for path,data in files.items():
  blob=git('hash-object','-w','--stdin',inp=data)
  git('update-index','--add','--cacheinfo','100644',blob,path,index=index)
 return git('write-tree','--missing-ok',index=index)
def commit(tree,parents,label):
 args=['commit-tree',tree]
 for p in parents:args+=['-p',p]
 return git(*args,inp=('SYNTHETIC REHEARSAL - NEVER PUBLISH: '+label+'\n').encode())
def reject(label,fn):
 try:fn()
 except (ValueError,KeyError,AssertionError):return label
 raise AssertionError('unexpected acceptance: '+label)

head=git('rev-parse','HEAD')
assert git('merge-base','--is-ancestor',a.AUTH_COMMIT,head)==''
assert (root/a.POST/'SOURCE_FREEZE_V3.json').exists() is False
assert (root/a.POST/'PRE_DISPATCH.json').exists() is False
assert not (root/'manual-surge-bushwhacker-evidence').exists()
files={name:(control/name).read_bytes() for name in a.CONTROL_FILES}
sourcefiles={path:(root/path).read_bytes() for path in (a.PRODUCTION,a.TEST,a.PINS_PATH)}
freezepath=root/a.POST/'SOURCE_FREEZE_V3.json';predpath=root/a.POST/'PRE_DISPATCH.json'
neg=[]
try:
 with tempfile.TemporaryDirectory(prefix='manual-v3-synthetic-index-') as tmp:
  index=Path(tmp)/'index'
  source_tree=write_tree(a.OLD_SOURCE,sourcefiles,index);source=commit(source_tree,[a.OLD_SOURCE],'provisional source')
  controls={n:dict(sha256=sha(data),blob=git('hash-object','-w','--stdin',inp=data)) for n,data in files.items()}
  base=dict(source=source,source_tree=source_tree,source_basis=a.OLD_SOURCE,candidate_index='02',binding_count=382,
      candidate_pins_blob=git('rev-parse',source+':'+a.PINS_PATH),inventory_sha256=controls['INVENTORY_V3.json']['sha256'],
      authorization_sha256=sha((root/a.POST/'AUTHORIZATION.json').read_bytes()),ordinary_total=19447,ordinary_skips=43,new_identity=a.NEW_IDENTITY)
  freeze=encoded(dict(schema='manual-transmission/post-failure-source-freeze/v1',qualification=base));freezepath.write_bytes(freeze)
  valfiles={a.CONTROL_DIR+'/'+n:b for n,b in files.items()};valfiles[a.WORKFLOW]=files['CI_ACTIVATION_V3.yml']
  validation_tree=write_tree(source,valfiles,index);validation=commit(validation_tree,[source],'validation')
  q=ledger.freeze(root,validation)
  assert q['source']==source and q['validation_tree']==validation_tree
  pred=dict(state='PASS',source=source,source_tree=source_tree,ordinary_total=19447,historical_skips=43,
      new_identity=a.NEW_IDENTITY,binding_count=382,hosted_activations=0,admitted=False,
      focused=dict(inside_information=4,woe=13,adventure=17,surge=20),
      controls=dict(inventory='PASS',historical_evidence='PASS',source_integrity='PASS',mutation_structure='PASS',readiness_derivation='PASS',control_rehearsal='PASS'),
      synthetic_only=True)
  predb=encoded(pred);predpath.write_bytes(predb)
  rehearsal=dict(state='PASS',synthetic_only=True,formal_runs=0,control_sha256={n:controls[n]['sha256'] for n in a.CONTROL_FILES})
  current=json.loads((root/a.NAMESPACE/'CURRENT.json').read_text())
  provider=dict(repository='GodaPupa/argentum-batshit-test',branch=a.BRANCH,active_branch_runs=0,prior_run=50243601761,
      prior_run_attempt=1,prior_run_conclusion='failure',new_workflow_preexisting_runs=0,new_workflow_next_run_number=1,new_allowance_used=False)
  reserved=ledger.reserve(root,current,q,rehearsal,dict(path=a.POST+'/PRE_DISPATCH.json',sha256=sha(predb)),provider)
  neg.append(reject('duplicate_reservation',lambda:ledger.reserve(root,reserved,q,rehearsal,dict(path=a.POST+'/PRE_DISPATCH.json',sha256=sha(predb)),provider)))
  wrong=copy.deepcopy(provider);wrong['active_branch_runs']=1
  neg.append(reject('active_hosted_run',lambda:ledger.reserve(root,current,q,rehearsal,dict(path=a.POST+'/PRE_DISPATCH.json',sha256=sha(predb)),wrong)))
  branchfiles={**sourcefiles,**{a.CONTROL_DIR+'/'+n:b for n,b in files.items()},a.POST+'/SOURCE_FREEZE_V3.json':freeze,
      a.POST+'/PRE_DISPATCH.json':predb,a.NAMESPACE+'/CURRENT.json':encoded(reserved)}
  firsttree=write_tree(head,branchfiles,index);first=commit(firsttree,[head,source],'reserved carrier')
  eventtree=write_tree(first,{a.WORKFLOW:files['CI_ACTIVATION_V3.yml']},index);event=commit(eventtree,[first,validation],'event')
  grant=json.loads(git('show','62b95ee8f854cb9a29830832c287106ad8baaac4:experiments/manual-transmission/autonomy/CURRENT.json'))['surge_bushwhacker_production_authorization']
  env=dict(event=event,first_parent=first,validation=validation,source=source,qualification=q,grant=grant,
      run='49999999999',attempt=1,job_id=199999999999,local_execution=False,
      post_failure_qualification=dict(recovery_id=a.EPOCH,branch=a.BRANCH,attempt=1,attempt_id=a.ATTEMPT_ID,candidate_index='02'))
  realgit=v.git
  def simulated_git(*args):
   if args==('diff','--name-only'):return ''
   if args==('rev-parse','HEAD'):return validation
   return realgit(*args)
  v.git=simulated_git
  a.validate_authority(v,env)
  for label,change in [
   ('old_spent_attempt',lambda x:x['post_failure_qualification'].__setitem__('attempt_id',a.EPOCH+'/java-pin-ci-01')),
   ('wrong_candidate',lambda x:x['post_failure_qualification'].__setitem__('candidate_index','03')),
   ('wrong_source',lambda x:x.__setitem__('source',a.OLD_SOURCE)),
   ('old_authority_scope',lambda x:x.__setitem__('java_pin_qualification',{})),
   ('changed_ordinary_total',lambda x:x['qualification'].__setitem__('ordinary_total',19446)),
   ('changed_qualifier_hash',lambda x:x['qualification']['control_files']['qualify_v3.py'].__setitem__('sha256','0'*64)),
   ('wrong_event_parent',lambda x:x.__setitem__('event',first)),
   ('wrong_run_attempt',lambda x:x.__setitem__('attempt',2)),
  ]:
   bad=copy.deepcopy(env);change(bad);neg.append(reject(label,lambda bad=bad:a.validate_authority(v,bad)))
  # Reuse the prior synthetic readiness fixture unchanged in its assertions,
  # adapting only its named V3 files and exact new binding count.
  old=root/a.NAMESPACE/'SPELL_FACE_SUCCESSOR_01/JAVA_PIN_QUALIFICATION_01/CONTROL_V2_DRAFT/rehearse_entrypoint.py'
  text=old.read_text().split('\ndef main():',1)[0]
  for oldstr,newstr in [('authority_v2','authority_v3'),('verify_dispatch_v2','verify_dispatch_v3'),('hosted_runtime_v2.py','hosted_runtime_v3.py'),('READINESS_CONTRACT_V2.json','READINESS_CONTRACT_V3.json'),('source_bindings_verified=381','source_bindings_verified=382')]:
   text=text.replace(oldstr,newstr)
  namespace={'__file__':str(control/'synthetic_readiness_fixture.py'),'__name__':'_manual_synthetic_readiness_v3'}
  exec(compile(text,str(old),'exec'),namespace)
  namespace.update(RUN=env['run'],JOB=env['job_id'],EVENT=event)
  with tempfile.TemporaryDirectory(prefix='manual-v3-synthetic-provider-') as temp:
   tmp=Path(temp);namespace['readiness'](tmp,env,files)
   os.environ.update(RUNNER_TEMP=str(tmp),GITHUB_ACTIONS='true',GITHUB_REPOSITORY='GodaPupa/argentum-batshit-test',
       GITHUB_REF='refs/heads/'+a.BRANCH,GITHUB_EVENT_NAME='push',GITHUB_SHA=event,GITHUB_RUN_ID=env['run'],
       GITHUB_RUN_ATTEMPT='1',GITHUB_RUN_NUMBER='1',GITHUB_JOB='verify')
   result=v.verify(env)
   assert result==json.loads(sourcefiles[a.PINS_PATH])
   old_run=subprocess.run;old_output=subprocess.check_output
   class BeforeFirstBuild(BaseException):pass
   def trap_run(argv,*args,**kwargs):
    if isinstance(argv,(list,tuple)) and argv and argv[0]=='scripts/gradle-locked':raise BeforeFirstBuild()
    return old_run(argv,*args,**kwargs)
   def trap_output(argv,*args,**kwargs):
    if argv==['git','diff','--name-only'] and Path(kwargs.get('cwd','')).resolve()==root:return b''
    return old_output(argv,*args,**kwargs)
   subprocess.run=trap_run;subprocess.check_output=trap_output;reached=False
   try:
    with contextlib.redirect_stdout(io.StringIO()):runpy.run_path(str(control/'qualify_v3.py'),run_name='__main__')
   except BeforeFirstBuild:reached=True
   finally:subprocess.run=old_run;subprocess.check_output=old_output
   assert reached,'versioned qualifier did not reach first build'
   evidence=root/'manual-surge-bushwhacker-evidence'
   restoration=json.loads((evidence/'RESTORATION.json').read_bytes())
   assert restoration['exact_normal_bytes'] is True and len(restoration['bindings'])==382
   assert not (evidence/'COMMANDS.json').exists()
   shutil.rmtree(evidence)
  exec(compile(Path(__file__).with_name('rehearse_receipt_v3_part.py').read_text(),'synthetic_receipt_fixture','exec'),globals())
  exec(compile(Path(__file__).with_name('rehearse_success_v3_part.py').read_text(),'synthetic_success_fixture','exec'),globals())
  print(json.dumps(dict(state='PASS',synthetic_only=True,formal_runs=0,refs_updated=0,receipt=receipt_result,success_receipt=success_result,
      qualifier_reached_first_build=True,behavioral_commands=0,real_historical_proofs=True,
      synthetic_readiness_with_real_auditor=True,source_bindings=382,
      negative_controls=neg,negative_count=len(neg),control_sha256={n:controls[n]['sha256'] for n in a.CONTROL_FILES}),indent=2))
finally:
 for p in (freezepath,predpath):
  if p.exists():p.unlink()
