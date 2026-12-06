import copy,importlib.util
from pathlib import Path
p=Path('experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/SPELL_FACE_SUCCESSOR_01/immutable_successor_readback_DRAFT.py');spec=importlib.util.spec_from_file_location('rb',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
mutants={'M01-surge-price':5,'M02-red-payment':20,'M03-paid-guard':32,'M04-other-filter':32,'M05-controller-filter':32,'M06-toughness':32,'M07-granted-haste':32,'M08-duration':32,'M09-intrinsic-haste':32,'M10-entity-only-exclusion':10,'M11-exclude-none':10,'M12-followed-origin':10,'M13-missing-choice':32,'M14-copy-choice':20}
r={k:dict(rows=n,executed=2,skips=n-2,failures=1) for k,n in mutants.items()};r.update(normal=dict(rows=67,skips=0,failures=0),restored=dict(rows=67,skips=0,failures=0),cards=dict(rows=401,skips=0,failures=0),ordinary=dict(rows=19446,skips=43,failures=0),client=dict(focused=70,full=70,typecheck=True));m.audit_counts(r);print('SYNTHETIC exact full gate counts PASS (no qualification)')
def probe(label,mut):
 x=copy.deepcopy(r);mut(x)
 try:m.audit_counts(x)
 except ValueError as e:print(label,'REJECT',e);return
 raise AssertionError(label+' accepted')
probe('missing ordinary row',lambda x:x['ordinary'].__setitem__('rows',19445))
probe('extra skip',lambda x:x['ordinary'].__setitem__('skips',44))
probe('missing mutation witness',lambda x:x['M14-copy-choice'].__setitem__('failures',0))
probe('missing mutation control',lambda x:x['M14-copy-choice'].__setitem__('executed',1))
probe('missing restored suite row',lambda x:x['restored'].__setitem__('rows',66))
probe('missing client gate',lambda x:x['client'].__setitem__('typecheck',False))
for path in ('../escape','/absolute','a/../../escape','a\\b'):
 try:m.safe_name(path)
 except ValueError:print('unsafe path REJECT',path)
 else:raise AssertionError('unsafe name accepted '+path)
try:m.oid('PENDING_SOURCE','draft source')
except ValueError:print('unfinalized source pin REJECT')
else:raise AssertionError('unfinalized source accepted')
