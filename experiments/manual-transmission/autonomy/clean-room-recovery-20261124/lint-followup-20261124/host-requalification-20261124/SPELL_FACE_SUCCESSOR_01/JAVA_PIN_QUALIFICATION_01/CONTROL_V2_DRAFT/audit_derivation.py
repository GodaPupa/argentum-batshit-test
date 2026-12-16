"""Check that versioned controls retain the frozen behavioral and audit gates."""
from pathlib import Path
import ast
import hashlib
import json
import yaml

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'.git').exists())
RECORD=ROOT/'experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114'
OLD=ROOT/'experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/SPELL_FACE_SUCCESSOR_01'


def node_map(path):
    parsed=ast.parse(path.read_text())
    return {node.name:ast.dump(node,include_attributes=False) for node in parsed.body if isinstance(node,(ast.FunctionDef,ast.ClassDef))}


def methods(path,cls):
    parsed=ast.parse(path.read_text());node=next(x for x in parsed.body if isinstance(x,ast.ClassDef) and x.name==cls)
    return {x.name:ast.dump(x,include_attributes=False) for x in node.body if isinstance(x,ast.FunctionDef)}


def function_text(path,name,cls=None):
    text=path.read_text();tree=ast.parse(text)
    nodes=tree.body if cls is None else next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==cls).body
    return ast.get_source_segment(text,next(x for x in nodes if isinstance(x,ast.FunctionDef) and x.name==name))


def reverse_once(value,old,new):
    assert value.count(new)==1,(new[:80],value.count(new))
    return value.replace(new,old,1)


def main():
    pins=json.loads((RECORD/'CANDIDATE_PINS.json').read_text());assert len(pins['bindings'])==381
    for path,pin in pins['bindings'].items():
        data=(ROOT/path).read_bytes();assert pin=={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()},path
    old=(RECORD/'verify_dispatch.py').read_text();new=(HERE/'verify_dispatch_v2.py').read_text()
    new=reverse_once(new,"P=Path(__file__).resolve().parent\nROOT=P.parents[3]\nRECORD=P.relative_to(ROOT).as_posix()\n",
        "ROOT=next(p for p in Path(__file__).resolve().parents if (p/'.git').exists())\nRECORD='experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114'\nP=ROOT/RECORD\nfrom authority_v2 import validate_authority, validate_readiness\n")
    new=reverse_once(new,"    spell_face='spell_face_successor' in envelope\n    if spell_face:verify_spell_face_authority_draft(envelope)\n",
        "    java_pin='java_pin_qualification' in envelope\n    spell_face='spell_face_successor' in envelope or java_pin\n    if java_pin:validate_authority(sys.modules[__name__],envelope)\n    elif spell_face:verify_spell_face_authority_draft(envelope)\n")
    new=reverse_once(new,"    if spell_face:verify_spell_face_readiness_draft(envelope)\n    elif host_requalification:verify_host_runtime_readiness(envelope)\n    return pins\n",
        "    if java_pin:validate_readiness(sys.modules[__name__],envelope)\n    elif spell_face:verify_spell_face_readiness_draft(envelope)\n    elif host_requalification:verify_host_runtime_readiness(envelope)\n    return pins\n")
    assert new==old,'verifier has an unapproved change outside the versioned route'
    old=(RECORD/'qualify.py').read_text();new=(HERE/'qualify_v2.py').read_text()
    new=reverse_once(new,"from audit_reports import check_rows,audit_all,require,digest\nfrom verify_dispatch import verify\nP=Path(__file__).resolve().parent;R=P.parents[3];E=R/'manual-surge-bushwhacker-evidence'\n",
        "R=next(p for p in Path(__file__).resolve().parents if (p/'.git').exists())\nP=R/'experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114'\nsys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.insert(1,str(P))\nfrom audit_reports import check_rows,audit_all,require,digest\nfrom verify_dispatch_v2 import verify\nE=R/'manual-surge-bushwhacker-evidence'\n")
    assert new==old,'qualifier has an unapproved behavioral change'
    old=(OLD/'hosted_runtime_successor.py').read_text();new=(HERE/'hosted_runtime_v2.py').read_text()
    marker="CONTROL_DIR = 'experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/SPELL_FACE_SUCCESSOR_01/JAVA_PIN_QUALIFICATION_01/CONTROL_V2_DRAFT'\n"
    new=reverse_once(new,'',marker)
    start=new.index('def control_state(repo, q):\n');end=new.index('def test_executor_label(argv):\n',start)
    new=new[:start]+new[end:]
    assert new.count('            control_state(repo, q)\n')==2
    new=new.replace('            control_state(repo, q)\n','')
    extra="            entrypoint = repo / CONTROL_DIR / 'qualify_v2.py'\n            require(entrypoint.is_file() and not entrypoint.is_symlink() and sha(entrypoint.read_bytes()) == q['control_files']['qualify_v2.py']['sha256'], 'Exact versioned qualifier entry point')\n"
    new=reverse_once(new,'',extra)
    new=reverse_once(new,'            # The unchanged qualifier re-verifies source and authority itself before gates.\n',
        '            # The versioned qualifier re-verifies the unchanged source and the new authority.\n')
    new=reverse_once(new,"            print('START HOSTED_QUALIFICATION: one unchanged frozen invocation', flush=True)\n            qualification_result = command(['python3', str(repo / RECORD / 'qualify.py')], repo, env,\n",
        "            print('START HOSTED_QUALIFICATION: one versioned control invocation with frozen behavioral gates', flush=True)\n            qualification_result = command(['python3', str(entrypoint)], repo, env,\n")
    assert new==old,'hosted runtime has an unapproved readiness or qualification change'
    previous=node_map(OLD/'hosted_runtime_successor.py');versioned=node_map(HERE/'hosted_runtime_v2.py')
    assert set(versioned)==set(previous)|{'control_state'}
    for name in set(previous)-{'run_hosted'}:assert previous[name]==versioned[name],('runtime function changed',name)
    before=node_map(OLD/'receive_successor.py');after=node_map(HERE/'receive_v2.py')
    assert set(before)==set(after)
    for name in set(before)-{'envelope_scope_check','verify_expected_topology','independent_audit'}:
        assert before[name]==after[name],('receiver function changed',name)
    before=function_text(OLD/'receive_successor.py','envelope_scope_check')
    after=function_text(HERE/'receive_v2.py','envelope_scope_check')
    after=after.replace("actual['run_number']==3","actual['run_number']==2").replace("EPOCH + '/java-pin-ci-01'","EPOCH + '/spell-face-ci-01'")
    assert after==before,'receiver identity checks changed outside the authorized run and attempt'
    before=function_text(OLD/'receive_successor.py','independent_audit')
    after=function_text(HERE/'receive_v2.py','independent_audit')
    after=after.replace("['python3',str(Path(command['cwd'])/CONTROL_DIR/'qualify_v2.py')]", "['python3',str(Path(command['cwd'])/RECORD/'qualify.py')]")
    assert after==before,'receiver raw audit changed beyond the qualified entry command'
    before=methods(OLD/'immutable_successor_readback.py','Reader');after=methods(HERE/'immutable_readback_v2.py','Reader')
    assert set(before)==set(after)
    for name in set(before)-{'metadata','topology','provenance','api','hosted_runtime','frozen_evidence'}:
        assert before[name]==after[name],('readback method changed',name)
    before=function_text(OLD/'immutable_successor_readback.py','api','Reader')
    after=function_text(HERE/'immutable_readback_v2.py','api','Reader').replace("exact_int(run['run_number'],3,'API run number')","exact_int(run['run_number'],2,'API run number')")
    assert after==before,'provider API checks changed beyond the run number'
    before=function_text(OLD/'immutable_successor_readback.py','hosted_runtime','Reader')
    after=function_text(HERE/'immutable_readback_v2.py','hosted_runtime','Reader').replace("['python3',str(Path(command['cwd'])/CONTROL_DIR/'qualify_v2.py')]", "['python3',str(Path(command['cwd'])/RECORD/'qualify.py')]")
    assert after==before,'hosted runtime readback changed beyond the qualified entry command'
    before=function_text(OLD/'immutable_successor_readback.py','frozen_evidence','Reader')
    after=function_text(HERE/'immutable_readback_v2.py','frozen_evidence','Reader').replace("event['java_pin_qualification']['attempt']", "event['spell_face_successor']['attempt']")
    assert after==before,'frozen evidence checks changed beyond the authority key'
    assert node_map(OLD/'immutable_successor_readback.py')['audit_counts']==node_map(HERE/'immutable_readback_v2.py')['audit_counts']
    prior=json.loads((OLD/'READINESS_CONTRACT_SUCCESSOR.json').read_text());current=json.loads((HERE/'READINESS_CONTRACT_V2.json').read_text())
    assert {k for k in prior if prior[k]!=current[k]}=={'jdk_setup_version'} and current['jdk_setup_version']=='21.0.13+9.0.LTS'
    inv=json.loads((OLD/'PROSPECTIVE_ORDINARY_INVENTORY_FROZEN.json').read_text())
    assert (inv['baseline_total'],inv['additive_total'],inv['successor_total'],inv['baseline_historical_skips'],inv['added_skips'])==(19429,17,19446,43,0)
    assert len(inv['identities'])==len(set(inv['identities']))==17
    mutants=json.loads((RECORD/'COMPILE_WITNESSES.json').read_text())['mutants'];assert len(mutants)==14 and len({m['id'] for m in mutants})==14
    workflow=yaml.load((HERE/'CI_ACTIVATION_V2.yml').read_text(),Loader=yaml.BaseLoader)
    assert workflow['on']['push']['branches']==['manual-transmission/clean-room-recovery-20261124']
    assert workflow['on']['push']['paths']==['.github/workflows/manual-host-requalification-surge-bushwhacker-20261124.yml']
    job=workflow['jobs']['verify'];assert job['if']=='github.run_number == 3 && github.run_attempt == 1' and job['runs-on']=='ubuntu-24.04'
    steps=job['steps'];java=[x for x in steps if x.get('uses','').startswith('actions/setup-java@')]
    assert len(java)==1 and java[0]['uses']=='actions/setup-java@cf277c60eb25467037889841efdb72551f06f6c3'
    assert java[0]['with']=={'distribution':'temurin','java-version':'21.0.13+9.0.LTS'}
    assert any(x.get('uses')=='actions/checkout@11d5960a326750d5838078e36cf38b85af677262' for x in steps)
    assert any(x.get('uses')=='actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02' for x in steps)
    code=next(x['run'] for x in steps if x.get('name')=='Authenticate the one successor grant and immutable source before readiness')
    python=code.split("python3 - <<'PYCODE'\n",1)[1].rsplit('\nPYCODE',1)[0];compile(python,'synthetic-workflow-auth','exec')
    assert "attempt_id=epoch+'/java-pin-ci-01'" in python and 'module.validate_authority(module,envelope)' in python
    assert "spell-face-ci-01" not in python and 'hosted_runtime_v2.py' in python
    print(json.dumps(dict(state='DERIVATION_AUDIT_PASS',source_bindings=381,qualifier_behavior='byte-identical after exact entry plumbing reversal',
        verifier_history='byte-identical after exact v2 route reversal',runtime_unchanged_functions=len(previous)-1,
        ordinary_total=19446,historical_skips=43,mutation_controls=14,workflow='versioned pin and guard verified',formal_runs=0),indent=2))


if __name__=='__main__':main()
