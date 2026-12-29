# All objects and provider observations here are fabricated and unreferenced.
import io,types,zipfile
import receive_v3 as recv, immutable_readback_v3 as rb, receipt_ledger_v3 as rledger
run_id=int(env['run']);job_id=env['job_id'];artifact_id=299999999999
hosted=dict(schema='manual-transmission/hosted-run/v1',state='ACTIVATION_OR_SETUP_FAILED_ORIGINAL_RUNTIME_EVIDENCE_PRESERVED',
 selected_plan='B_HOSTED_ONCE',execution_environment='github_hosted',local_pass=False,event=event,run_id=run_id,job_id=job_id,
 source=source,source_tree=source_tree,validation=validation,readiness_sequences_started=0,readiness_sequences_completed=0,
 qualification_starts=0,qualification_completed=0,admitted=False)
members={'HOSTED_RUN.json':encoded(hosted),'RECOVERY_EVENT.json':encoded(env),'READINESS_CONTRACT.json':files['READINESS_CONTRACT_V3.json']}
members['MANIFEST.json']=encoded({k:sha(b) for k,b in members.items()})
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z:
 for name,data in members.items():z.writestr(name,data)
archive=buf.getvalue()
meta=dict(repository=recv.REPOSITORY,branch=recv.BRANCH,epoch=recv.EPOCH,candidate_index='02',event=event,
 source=source,source_tree=source_tree,validation=validation,validation_tree=q['validation_tree'],
 workflow_blob=q['workflow_blob'],workflow_sha256=q['workflow_sha256'],protocol_blob=recv.PROTOCOL_BLOB,
 candidate_pins_blob=q['candidate_pins_blob'],run_id=run_id,job_id=job_id,artifact_id=artifact_id,
 artifact_name=recv.ARTIFACT_PREFIX+str(run_id),artifact_digest='sha256:'+sha(archive),artifact_size=len(archive),
 attempt=1,run_number=1,status='completed',job_status='completed',conclusion='failure',job_conclusion='failure',
 already_received=False,fresh_reconciliation=True,sole_writer=True,automation_disabled=True,first_parent=first,
 workflow_path=recv.WORKFLOW,recovery_id=recv.EPOCH,charter_commit=recv.CHARTER_COMMIT,charter_blob=recv.CHARTER_BLOB,
 charter_sha256=recv.CHARTER_SHA256,lane='ci',attempt_id=a.ATTEMPT_ID,prior_receipt_count=0,
 selected_plan='B_HOSTED_ONCE',execution_environment='github_hosted',local_pass=False)
assert set(meta)==recv.META_KEYS
provider_run=dict(id=run_id,run_attempt=1,run_number=1,repository=dict(full_name=recv.REPOSITORY,id=1361473449),
 head_branch=recv.BRANCH,head_sha=event,event='push',path=recv.WORKFLOW,status='completed',conclusion='failure')
provider_job=dict(id=job_id,run_id=run_id,head_sha=event,name='verify',status='completed',conclusion='failure',labels=['ubuntu-24.04'])
activated=ledger.observe_activation(root,reserved,event,provider_run,provider_job)
neg.append(reject('activation_replay',lambda:ledger.observe_activation(root,activated,event,provider_run,provider_job)))
recv.configure(root,meta)
for key,value in [('run_id',run_id+1),('job_id',job_id+1),('workflow_blob','f'*40),('artifact_digest','sha256:'+'f'*64),
                  ('run_number',2),('attempt_id',a.EPOCH+'/java-pin-ci-01')]:
 bad=copy.deepcopy(meta);bad[key]=value
 neg.append(reject('receiver_'+key,lambda bad=bad:recv.envelope_scope_check(bad,meta)))
claim=rledger.evolve(activated,'reserve',metadata=meta)
observed={
 'EXPECTED.json':encoded(meta),
 'GITHUB_RUN.json':encoded(provider_run),
 'GITHUB_JOB.json':encoded(provider_job),
 'GITHUB_ARTIFACT.json':encoded(dict(id=artifact_id,size_in_bytes=len(archive),name=meta['artifact_name'],digest=meta['artifact_digest'],
  expired=False,workflow_run=dict(id=run_id,head_sha=event,head_branch=recv.BRANCH,repository_id=1361473449))),
}
with tempfile.TemporaryDirectory(prefix='manual-v3-synthetic-receiving-') as location:
 tmp=Path(location);recindex=tmp/'index';current_path=a.NAMESPACE+'/CURRENT.json'
 claimfiles={current_path:encoded(claim),**{rb.PLAN_DIRECTORY+'/'+k:b for k,b in observed.items()}}
 claimtree=write_tree(event,claimfiles,recindex);claim_commit=commit(claimtree,[event],'synthetic download claim')
 archive_path=tmp/'synthetic-original.zip';archive_path.write_bytes(archive);dest=tmp/'received'
 real_check_output=subprocess.check_output
 def clean_checkout_simulation(argv,*args,**kwargs):
  if argv==['git','diff','--name-only'] and Path(kwargs.get('cwd','')).resolve()==root:return b''
  return real_check_output(argv,*args,**kwargs)
 subprocess.check_output=clean_checkout_simulation
 try:received=recv.receive(archive_path,meta,copy.deepcopy(meta),dest)
 finally:subprocess.check_output=real_check_output
 assert received['state']=='FAILED_OR_INCOMPLETE_ORIGINAL_PRESERVED' and received['admitted'] is False,received
 assert 'setup failed before readiness' in received['blocker'],received
 hosted_receipt=dict(schema='manual-transmission/hosted-receiving-summary/v1',execution_environment='github_hosted',
  local_pass=False,selected_plan='B_HOSTED_ONCE',original_receiver_state=received['state'],
  original_receiver_receipt_sha256=sha((dest/'RECEIPT.json').read_bytes()),admitted=False,runtime=recv._RUNTIME_PROOF,
  state='HOSTED_FAILED_OR_INCOMPLETE_ORIGINAL_PRESERVED')
 (dest/'HOSTED_RECEIPT.json').write_bytes(encoded(hosted_receipt))
 state=rledger.evolve(claim,'download_pending')
 neg.append(reject('wrong_original_bytes',lambda:rledger.evolve(state,'download_verified',archive=archive+b'x')))
 state=rledger.evolve(state,'download_verified',archive=archive);state=rledger.evolve(state,'receive_pending')
 state=rledger.evolve(state,'receipt_published',receipt=received,runtime=dict(readiness_started=0,readiness_completed=0,qualification_started=0,qualification_completed=0))
 binding=lambda name:dict(commit=claim_commit,path=rb.PLAN_DIRECTORY+'/'+name,sha256=sha(observed[name]))
 claim_record=dict(commit=claim_commit,current_path=current_path,current_sha256=sha(claimfiles[current_path]),
                   **{k:meta[k] for k in rledger.IDENTITY})
 provenance=dict(schema='manual-transmission/spell-face-receiving-provenance/v1',download_reservation=claim_record,
   expected=binding('EXPECTED.json'),api_observations={k:binding(v) for k,v in rb.API_FILES.items()},
   receiver=dict(commit=first,path=rb.RECEIVER_PATH,**q['control_files']['receive_v3.py']))
 published={rb.DIRECTORY+'/'+p.name:p.read_bytes() for p in dest.iterdir() if p.is_file() and p.name!='original.zip'}
 published.update({rb.DIRECTORY+'/META.json':encoded(meta),rb.DIRECTORY+'/RECEIVING_PROVENANCE.json':encoded(provenance),current_path:encoded(state)})
 published.update({rb.DIRECTORY+'/'+k:b for k,b in observed.items()})
 receipt_tree=write_tree(claim_commit,published,recindex);receipt_commit=commit(receipt_tree,[claim_commit],'synthetic failure receipt')
 args=types.SimpleNamespace(repo=root,receipt_commit=receipt_commit,directory=rb.DIRECTORY,expected_live_head=receipt_commit,remote='synthetic')
 rb.bind_source(args)
 reader=rb.Reader(args);real_reader_git=reader.git
 def simulated_provider(*arguments):
  if arguments and arguments[0]=='ls-remote':return (receipt_commit+'\t'+rb.REF+'\n').encode()
  if arguments==('diff','--name-only'):return b''
  return real_reader_git(*arguments)
 reader.git=simulated_provider
 scratch=tmp/'readback';scratch.mkdir();code=reader.run(scratch)
 assert code==1 and reader.report['state']=='ORIGINAL_HOSTED_FAILURE_EVIDENCE_READBACK_VERIFIED',json.dumps(reader.report,indent=2)
 assert reader.report['complete_failure_evidence_readback'] and reader.report['scientific_admission'] is False
 after=rledger.evolve(state,'readback_published',readback=reader.report)
 assert after['java_pin_qualification_01']==current['java_pin_qualification_01']
 original_file=reader.file
 for filename,key,value in [('GITHUB_JOB.json','id',job_id+1),('GITHUB_RUN.json','run_number',2),('GITHUB_ARTIFACT.json','digest','sha256:'+'f'*64)]:
  bad=json.loads(observed[filename]);bad[key]=value
  reader.file=lambda name,filename=filename,bad=bad:encoded(bad) if name==filename else original_file(name)
  neg.append(reject('readback_'+filename+'_'+key,reader.api))
 reader.file=original_file
 receipt_result=dict(synthetic_setup_failure=True,receiver_state=received['state'],readback_state=reader.report['state'],
                     immutable_byte_readback=True,remote_observation='SYNTHETIC',admitted=False)
