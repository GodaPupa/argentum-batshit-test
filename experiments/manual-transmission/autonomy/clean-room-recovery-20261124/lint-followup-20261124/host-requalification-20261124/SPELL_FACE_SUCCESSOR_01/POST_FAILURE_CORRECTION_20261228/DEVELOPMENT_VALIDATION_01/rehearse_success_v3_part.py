# Entire archive below is synthetic. The previously failed raw evidence is
# copied into temporary scratch and edited there solely to exercise pass-path controls.
from collections import defaultdict
import base64,xml.etree.ElementTree as ET
import audit_v3 as audit_adapter
old_dir=root/a.NAMESPACE/'SPELL_FACE_SUCCESSOR_01/JAVA_PIN_QUALIFICATION_01/RECEIVED_CI_01'
old_archive=b''.join(base64.b64decode(p.read_bytes()) for p in sorted(old_dir.glob('original.part*.b64')))
assert len(old_archive)==9980277 and sha(old_archive)=='599dc7332112a3295e9b183a485e2d712b77e84004c03a84829177fbcb112611'
with tempfile.TemporaryDirectory(prefix='manual-v3-synthetic-success-') as location:
 tmp=Path(location);out=tmp/'archive-content';out.mkdir();qual=out/'qualification'
 with zipfile.ZipFile(io.BytesIO(old_archive)) as z:
  for member in z.infolist():
   if member.is_dir() or not member.filename.startswith('qualification/'):continue
   path=Path(member.filename)
   assert not path.is_absolute() and '..' not in path.parts
   dest=out/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(member))
 (qual/'FAILURE.txt').unlink(missing_ok=True)
 # Change exactly the one historical failure and add the proposed regression in scratch.
 xmls=list((qual/'ordinary').rglob('TEST-com.wingedsheep.engine.scenarios.InsideInformationScenarioTest.xml'))
 assert len(xmls)==1
 tree=ET.parse(xmls[0]);suite=tree.getroot();failed=[c for c in suite.iter('testcase') if c.find('failure') is not None]
 assert len(failed)==1;failed[0].remove(failed[0].find('failure'))
 suite.set('failures',str(int(suite.get('failures'))-1))
 _,klass,name=a.NEW_IDENTITY.split('\t');ET.SubElement(suite,'testcase',classname=klass,name=name,time='0')
 suite.set('tests',str(int(suite.get('tests'))+1));tree.write(xmls[0],encoding='utf-8',xml_declaration=True)
 pins=json.loads(sourcefiles[a.PINS_PATH]);(qual/'CANDIDATE_PINS.json').write_bytes(sourcefiles[a.PINS_PATH])
 for path in pins['bindings']:
  dst=qual/'frozen-source'/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes((root/path).read_bytes())
 (qual/'RECOVERY_EVENT.json').write_bytes(encoded(env))
 (qual/'RESTORATION.json').write_bytes(encoded(dict(exact_normal_bytes=True,bindings=pins['bindings'])))
 commands=json.loads((qual/'COMMANDS.json').read_text());byname={c['name']:c for c in commands}
 byname['ordinary']['returncode']=0
 for name in ('client-install','client-focused','client-full','client-typecheck','metadata-printing','metadata-assay'):
  commands.append(dict(name=name,argv=['SYNTHETIC'],cwd='/synthetic',returncode=0))
 (qual/'COMMANDS.json').write_bytes(encoded(commands))
 matrix=json.loads((root/a.RECORD/'TEST_MATRIX.json').read_text())
 contract=json.loads((root/'experiments/manual-transmission/research/final-compatibility-inventory-r1-20261027/CLIENT64_CONTRACT.json').read_text())
 cases=defaultdict(list)
 for path,names in contract['client_cases'].items():cases[path].extend(names)
 for row in matrix['rows']:
  if row['family']=='client':cases[row['path']].append(row['name'])
 assert sum(map(len,cases.values()))==70
 report=dict(success=True,testResults=[dict(name='/synthetic/'+path,assertionResults=[dict(status='passed',title=n) for n in names]) for path,names in cases.items()])
 (qual/'client-focused.json').write_bytes(encoded(report));(qual/'client-full.json').write_bytes(encoded(report))
 (qual/'metadata-assay.stdout').write_text('SYNTHETIC ONLY\n')
 (qual/'ASSAY_CLASSIFICATION.json').write_bytes(encoded(dict(all_rows_classified=True,unexplained_drift=[])))
 (qual/'RESULT.json').write_bytes(encoded(dict(state='ALL_LOCAL_GATES_PASS_ORIGINAL_RECEIVING_REQUIRED',admitted=False)))
 fresh=audit_adapter.audit_all(qual,auditor_path=root/a.RECORD/'audit_reports.py',inventory_path=control/'INVENTORY_V3.json')
 assert fresh['ordinary']==dict(rows=19447,skips=43,failures=0)
 (qual/'AUDIT.json').write_bytes(encoded(fresh))
 (qual/'MANIFEST.json').write_bytes(encoded({p.relative_to(qual).as_posix():sha(p.read_bytes()) for p in sorted(qual.rglob('*')) if p.is_file() and p!=qual/'MANIFEST.json'}))
 # The exact previous synthetic readiness helper creates synthetic, fully bound readiness.
 readroot=tmp/'readiness-fixture';readroot.mkdir();namespace['readiness'](readroot,env,files)
 runtime=readroot/'manual-host-requalification-runtime'
 for p in runtime.rglob('*'):
  if p.is_file():
   dst=out/p.relative_to(runtime);dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(p.read_bytes())
 end='2026-11-25T20:00:05+00:00';start='2026-11-25T20:00:04+00:00'
 host=dict(schema='manual-transmission/hosted-run/v1',state='HOSTED_QUALIFICATION_PASS_ORIGINAL_RECEIVING_REQUIRED',
  selected_plan='B_HOSTED_ONCE',execution_environment='github_hosted',local_pass=False,admitted=False,
  source=source,source_tree=source_tree,validation=validation,event=event,run_id=run_id,job_id=job_id,
  readiness_sequences_started=1,readiness_sequences_completed=1,qualification_starts=1,qualification_completed=1,
  readiness_ended_utc='2026-11-25T20:00:03+00:00',qualification_started_utc=start,qualification_ended_utc=end,
  qualification_returncode=0,source_restored=True,source_bindings_verified=382,host_settings_unchanged=True,
  qualification_host_settings_sha256=sha((out/'HOST_SETTINGS.json').read_bytes()))
 (out/'HOSTED_RUN.json').write_bytes(encoded(host))
 cwd='/synthetic/repository'
 (out/'QUALIFICATION_COMMAND.json').write_bytes(encoded(dict(argv=['python3',str(Path(cwd)/a.CONTROL_DIR/'qualify_v3.py')],cwd=cwd,
  returncode=0,timed_out=False,started_utc=start,ended_utc=end)))
 (out/'MANIFEST.json').write_bytes(encoded({p.relative_to(out).as_posix():sha(p.read_bytes()) for p in sorted(out.rglob('*')) if p.is_file() and p!=out/'MANIFEST.json'}))
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
  for p in sorted(out.rglob('*')):
   if p.is_file():z.write(p,p.relative_to(out).as_posix())
 payload=buf.getvalue()
 success_meta=copy.deepcopy(meta);success_meta.update(artifact_size=len(payload),artifact_digest='sha256:'+sha(payload),conclusion='success',job_conclusion='success')
 success_run=dict(provider_run,conclusion='success');success_job=dict(provider_job,conclusion='success')
 success_claim=rledger.evolve(activated,'reserve',metadata=success_meta)
 success_observed={'EXPECTED.json':encoded(success_meta),'GITHUB_RUN.json':encoded(success_run),'GITHUB_JOB.json':encoded(success_job),
  'GITHUB_ARTIFACT.json':encoded(dict(id=artifact_id,size_in_bytes=len(payload),name=success_meta['artifact_name'],digest=success_meta['artifact_digest'],
      expired=False,workflow_run=dict(id=run_id,head_sha=event,head_branch=recv.BRANCH,repository_id=1361473449)))}
 cfiles={a.NAMESPACE+'/CURRENT.json':encoded(success_claim),**{rb.PLAN_DIRECTORY+'/'+k:b for k,b in success_observed.items()}}
 sc_tree=write_tree(event,cfiles,index);sc=commit(sc_tree,[event],'synthetic success download claim')
 source_zip=tmp/'synthetic.zip';source_zip.write_bytes(payload);dest=tmp/'received'
 real_check_output=subprocess.check_output
 def clean_checkout_simulation(argv,*args,**kwargs):
  if argv==['git','diff','--name-only'] and Path(kwargs.get('cwd','')).resolve()==root:return b''
  return real_check_output(argv,*args,**kwargs)
 subprocess.check_output=clean_checkout_simulation
 try:result=recv.receive(source_zip,success_meta,copy.deepcopy(success_meta),dest)
 finally:subprocess.check_output=real_check_output
 assert result['state']=='RAW_AUDIT_PASS_READBACK_PENDING',result.get('blocker')
 assert result['audit']==fresh
 hosted_receipt=dict(schema='manual-transmission/hosted-receiving-summary/v1',execution_environment='github_hosted',local_pass=False,
  selected_plan='B_HOSTED_ONCE',original_receiver_state=result['state'],original_receiver_receipt_sha256=sha((dest/'RECEIPT.json').read_bytes()),
  admitted=False,runtime=recv._RUNTIME_PROOF,state='HOSTED_RAW_AUDIT_PASS_READBACK_PENDING')
 (dest/'HOSTED_RECEIPT.json').write_bytes(encoded(hosted_receipt))
 state=rledger.evolve(success_claim,'download_pending');state=rledger.evolve(state,'download_verified',archive=payload)
 state=rledger.evolve(state,'receive_pending');state=rledger.evolve(state,'receipt_published',receipt=result,
  runtime=dict(readiness_started=1,readiness_completed=1,qualification_started=1,qualification_completed=1))
 bind=lambda n:dict(commit=sc,path=rb.PLAN_DIRECTORY+'/'+n,sha256=sha(success_observed[n]))
 provenance=dict(schema='manual-transmission/spell-face-receiving-provenance/v1',
  download_reservation=dict(commit=sc,current_path=a.NAMESPACE+'/CURRENT.json',current_sha256=sha(cfiles[a.NAMESPACE+'/CURRENT.json']),
                            **{k:success_meta[k] for k in rledger.IDENTITY}),
  expected=bind('EXPECTED.json'),api_observations={k:bind(v) for k,v in rb.API_FILES.items()},
  receiver=dict(commit=first,path=rb.RECEIVER_PATH,**q['control_files']['receive_v3.py']))
 published={rb.DIRECTORY+'/'+p.name:p.read_bytes() for p in dest.iterdir() if p.is_file() and p.name!='original.zip'}
 published.update({rb.DIRECTORY+'/META.json':encoded(success_meta),rb.DIRECTORY+'/RECEIVING_PROVENANCE.json':encoded(provenance),a.NAMESPACE+'/CURRENT.json':encoded(state)})
 published.update({rb.DIRECTORY+'/'+k:b for k,b in success_observed.items()})
 rt=write_tree(sc,published,index);receipt_commit=commit(rt,[sc],'synthetic success receipt')
 args=types.SimpleNamespace(repo=root,receipt_commit=receipt_commit,directory=rb.DIRECTORY,expected_live_head=receipt_commit,remote='synthetic')
 rb.bind_source(args);reader=rb.Reader(args);reader_git=reader.git
 def simulated_provider(*arguments):
  if arguments and arguments[0]=='ls-remote':return (receipt_commit+'\t'+rb.REF+'\n').encode()
  if arguments==('diff','--name-only'):return b''
  return reader_git(*arguments)
 reader.git=simulated_provider;scratch=tmp/'readback';scratch.mkdir();code=reader.run(scratch)
 assert code==0 and reader.report['state']=='ORIGINAL_HOSTED_PASS_READBACK_VERIFIED_ADMISSION_PENDING',json.dumps(reader.report.get('checks',{}),indent=2)
 assert reader.report['independent_raw_audit_verified'] is True and reader.report['scientific_admission'] is False
 final=rledger.evolve(state,'readback_published',readback=reader.report)
 assert final['post_failure_qualification_20261228']['state']=='ORIGINAL_HOSTED_PASS_READBACK_VERIFIED_ADMISSION_PENDING'
 success_result=dict(synthetic_only=True,receipt_state=result['state'],readback_state=reader.report['state'],
                     historical_raw_auditor='PASS_ON_SYNTHETIC_REPORTS',ordinary=fresh['ordinary'],admitted=False)
