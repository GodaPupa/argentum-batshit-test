"""Synthetic, no-dispatch rehearsal of the actual versioned qualifier entry.

Only synthetic Git/provider identities are mocked. Historical source/history
proofs and the full readiness auditor use their actual implementations. A trap
stops before any Gradle command; no hosted evidence is claimed.
"""
from pathlib import Path
import base64
import copy
import hashlib
import io
import importlib.util
import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / '.git').exists())
sys.path.insert(0, str(HERE))
import authority_v2 as authority
import verify_dispatch_v2 as verifier

RECORD = Path(verifier.RECORD)
EVIDENCE = ROOT / 'manual-surge-bushwhacker-evidence'
BASE = ROOT / verifier.HOST_NAMESPACE
FIRST, VALIDATION, EVENT = 'a' * 40, 'b' * 40, 'c' * 40
RUN, JOB = '49999999999', 199999999999
CHECKED = ('readiness_sequences_started', 'qualification_starts')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def stamp(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n')


def frozen_agent():
    """Reuse the original archived agent, verifying archive and member bytes."""
    original=BASE/'ARTIFACT_RECOVERY_01'
    parts=sorted(original.glob('original.part*.b64'))
    assert parts
    payload=b''.join(base64.b64decode(p.read_bytes()) for p in parts)
    assert len(payload)==8308418 and sha(payload)=='499b2c7a84f5507adc4862a11f9a7c0c976e9ee54d3b9552f7a4be6adfd4f227'
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        data=archive.read('host/byte-buddy-agent-1.18.10.jar')
    assert len(data)==267556 and sha(data)=='9cfa3c71c8f07bfb5f4c3c68db7715940d792801eba82d346fc343f7bd7c2401'
    return data


def fixture():
    current = json.loads((BASE / 'CURRENT.json').read_text())
    assert current['java_pin_qualification_01']['hosted_activations'] == 0
    assert current['spell_face_successor']['hosted_activations'] == 1
    q = json.loads((BASE / 'SPELL_FACE_SUCCESSOR_01/SOURCE_FREEZE_SUCCESSOR.json').read_text())['qualification']
    files = {name: (HERE / name).read_bytes() for name in authority.CONTROL_FILES}
    q.update(validation=VALIDATION, validation_tree='d'*40, workflow_path=authority.EXPECTED_WORKFLOW,
             workflow_blob=blob(files['CI_ACTIVATION_V2.yml']), workflow_sha256=sha(files['CI_ACTIVATION_V2.yml']),
             source_freeze_sha256=sha((BASE/'SPELL_FACE_SUCCESSOR_01/SOURCE_FREEZE_SUCCESSOR.json').read_bytes()),
             run_number=3, control_files={n: dict(sha256=sha(b), blob=blob(b)) for n, b in files.items()},
             readiness_contract_sha256=sha(files['READINESS_CONTRACT_V2.json']),
             readiness_helper_sha256=sha(files['hosted_runtime_v2.py']))
    current['java_pin_qualification_01'].update(state='QUALIFICATION_RESERVED',
        hosted_activation_reservations=1, hosted_activations=0, qualification_starts=0,
        attempt_id=authority.EXPECTED_ID, source_freeze=q,
        control_v2_rehearsal=dict(state='PASS',synthetic_only=True,formal_runs=0,
            control_sha256={n:q['control_files'][n]['sha256'] for n in authority.CONTROL_FILES}))
    historical = json.loads(verifier.raw(verifier.HISTORICAL_CHECKPOINT, 'experiments/manual-transmission/autonomy/CURRENT.json'))
    envelope = dict(event=EVENT, first_parent=FIRST, validation=VALIDATION, source=authority.SOURCE,
        qualification=q, grant=historical['surge_bushwhacker_production_authorization'], run=RUN,
        attempt=1, job_id=JOB, local_execution=False,
        java_pin_qualification=dict(recovery_id=verifier.HOST_EPOCH, branch=verifier.CLEAN_BRANCH,
            attempt=1, attempt_id=authority.EXPECTED_ID, candidate_index='02'))
    return current, envelope, files


def readiness(tmp, envelope, files):
    """All rows and host records below are synthetic; no readiness is run."""
    runtime = tmp / 'manual-host-requalification-runtime'
    tools = tmp / 'manual-host-requalification-tools'
    runtime.mkdir(); tools.mkdir()
    (tools / 'hosted_runtime.py').write_bytes(files['hosted_runtime_v2.py'])
    spec = importlib.util.spec_from_file_location('_synthetic_v2_runtime', tools/'hosted_runtime.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    contract = json.loads(files['READINESS_CONTRACT_V2.json'])
    (runtime/'READINESS_CONTRACT.json').write_bytes(files['READINESS_CONTRACT_V2.json'])
    stamp(runtime/'RECOVERY_EVENT.json', envelope); stamp(tmp/'RECOVERY_EVENT.json', envelope)
    stamp(runtime/'GITHUB_JOB_DISCOVERY.json', dict(total_count=1, jobs=[dict(name='verify',run_id=int(RUN),
          head_sha=EVENT,id=JOB,status='in_progress')]))
    src = runtime/'readiness'; src.mkdir()
    pin_bytes = (ROOT/RECORD/'CANDIDATE_PINS.json').read_bytes(); pins = json.loads(pin_bytes)
    (src/'CANDIDATE_PINS.json').write_bytes(pin_bytes)
    binds_hash=sha(json.dumps(pins['bindings'],sort_keys=True,separators=(',',':')).encode())
    stamp(src/'SOURCE_STATE.json', dict(before=pins['bindings'],after=pins['bindings'],tracked_clean_before=True,
        tracked_clean_after=True,test_sources=contract['test_sources'],expected_bindings_sha256=binds_hash))
    xml_dir=runtime/contract['readiness_xml_directory'];xml_dir.mkdir(parents=True)
    for klass in contract['selectors']:
        suite=ET.Element('testsuite',name=klass)
        for identity in contract['expected_identities']:
            _, k, name=identity.split('\t')
            if k==klass:ET.SubElement(suite,'testcase',classname=klass,name=name)
        (xml_dir/('TEST-'+klass+'.xml')).write_bytes(ET.tostring(suite))
    agent=frozen_agent()
    assert len(agent)==contract['agent']['bytes'] and sha(agent)==contract['agent']['sha256']
    (runtime/'host').mkdir();(runtime/'host/byte-buddy-agent-1.18.10.jar').write_bytes(agent)
    tc=dict(runner_environment='github-hosted',runner_os=contract['runner_os'],runner_arch=contract['runner_arch'],
        java_runtime_version=contract['jdk_runtime_version'],java_implementor='Eclipse Adoptium',java_executable='/synthetic/jdk/bin/java',
        node_version=contract['node_version'],npm_version=contract['npm_version'],gradle_version=contract['gradle_version'],
        agent=dict(path='/synthetic/agent.jar',bytes=len(agent),sha256=sha(agent)),docker_version_returncode=0,docker_info_returncode=0)
    stamp(runtime/'HOST_TOOLCHAIN.json',tc);(src/'gradle.stdout').write_text('Welcome to Gradle 9.6.1!\n')
    settings=dict(gradle_properties=contract['host_gradle_properties'],JAVA_TOOL_OPTIONS='-javaagent:/synthetic/agent.jar',
        GRADLE_USER_HOME='/synthetic/gradle',GRADLE_LOCK_SLOTS='1',GRADLE_OPTS='-Dorg.gradle.daemon=false',
        KOTEST_INCLUDE_PATTERN=None,UPDATE_SNAPSHOTS=None)
    stamp(runtime/'HOST_SETTINGS.json',settings)
    stamp(src/'TEST_WORKERS.json',[dict(java_tool_options=settings['JAVA_TOOL_OPTIONS'],gradle_user_home=settings['GRADLE_USER_HOME'],
        java_executable=tc['java_executable'],test_executor_label='Gradle Test Executor 1',
        argv=[module.WORKER_MAIN,"'Gradle Test Executor 1'"])])
    times=['2026-11-25T20:00:00+00:00','2026-11-25T20:00:01+00:00','2026-11-25T20:00:02+00:00','2026-11-25T20:00:03+00:00']
    settings_sha=sha((runtime/'HOST_SETTINGS.json').read_bytes())
    stamp(src/'COMMAND.json',dict(argv=contract['gradle_argv'],returncode=0,timed_out=False,
        started_utc=times[1],ended_utc=times[2],host_settings_sha256=settings_sha))
    parsed=module.parse_xml(runtime,contract);q=envelope['qualification']
    stamp(runtime/'HOSTED_READINESS.json',dict(schema='manual-transmission/hosted-readiness/v1',**module.bindings(envelope),
        state='PASS',readiness_sequence=1,gradle_invocations=1,contract_sha256=q['readiness_contract_sha256'],
        helper_sha256=q['readiness_helper_sha256'],source_bindings_verified=381,source_restored=True,gradle_returncode=0,
        summary=parsed['summary'],xml_sha256=parsed['xml_sha256'],expected_bindings_sha256=binds_hash,
        toolchain_sha256=sha((runtime/'HOST_TOOLCHAIN.json').read_bytes()),host_settings_sha256=settings_sha,
        started_utc=times[0],ended_utc=times[3]))


def main():
    assert not EVIDENCE.exists()
    assert not subprocess.check_output(['git','diff','--name-only'],cwd=ROOT).strip()
    original_git, original_raw = verifier.git, verifier.raw
    current, envelope, files = fixture()
    workflow=files['CI_ACTIVATION_V2.yml'];q=envelope['qualification']
    def fake_raw(ref,path):
        if ref==FIRST and path==verifier.HOST_NAMESPACE+'/CURRENT.json':return json.dumps(current).encode()
        if ref in (FIRST,VALIDATION) and path.startswith(authority.CONTROL_DIR+'/'):
            return files[path.rsplit('/',1)[1]]
        if ref in (EVENT,VALIDATION) and path==authority.EXPECTED_WORKFLOW:return workflow
        if ref==FIRST and path in (authority.EXPECTED_WORKFLOW,
                                   '.github/workflows/manual-candidate02-java-preflight-20261207.yml'):
            return original_raw(authority.BASELINE,path)
        if ref==FIRST and path.startswith(verifier.HOST_NAMESPACE+'/'):
            return (ROOT/path).read_bytes()
        return original_raw(ref,path)
    def fake_git(*args):
        special={('merge-base','--is-ancestor',authority.SOURCE,FIRST):'',
            ('diff','--name-only',authority.SOURCE,FIRST):verifier.HOST_NAMESPACE+'/CURRENT.json',
            ('show','-s','--format=%P',EVENT):FIRST+' '+VALIDATION,
            ('show','-s','--format=%P',VALIDATION):authority.SOURCE,
            ('diff','--name-only',authority.SOURCE,VALIDATION):'\n'.join([authority.EXPECTED_WORKFLOW]+[authority.CONTROL_DIR+'/'+n for n in authority.CONTROL_FILES]),
            ('diff','--name-only',FIRST,EVENT):authority.EXPECTED_WORKFLOW,
            ('rev-parse',VALIDATION+'^{tree}'):q['validation_tree'],
            ('rev-parse',EVENT+':'+authority.EXPECTED_WORKFLOW):q['workflow_blob'],
            ('rev-parse','HEAD'):VALIDATION}
        for n in authority.CONTROL_FILES:special[('rev-parse',FIRST+':'+authority.CONTROL_DIR+'/'+n)]=q['control_files'][n]['blob']
        return special[args] if args in special else original_git(*args)
    verifier.raw=fake_raw;verifier.git=fake_git
    old_run=subprocess.run
    class FirstBuildBoundary(BaseException):pass
    def trap(argv,*args,**kwargs):
        if isinstance(argv,(list,tuple)) and argv and argv[0]=='scripts/gradle-locked':raise FirstBuildBoundary('before first build')
        return old_run(argv,*args,**kwargs)
    with tempfile.TemporaryDirectory(prefix='manual-v2-synthetic-') as location:
        tmp=Path(location);readiness(tmp,envelope,files)
        os.environ.update(RUNNER_TEMP=str(tmp),GITHUB_ACTIONS='true',GITHUB_REPOSITORY='GodaPupa/argentum-batshit-test',
            GITHUB_REF='refs/heads/'+verifier.CLEAN_BRANCH,GITHUB_EVENT_NAME='push',GITHUB_SHA=EVENT,
            GITHUB_RUN_ID=RUN,GITHUB_RUN_ATTEMPT='1',GITHUB_RUN_NUMBER='3',GITHUB_JOB='verify')
        subprocess.run=trap
        reached=False
        try:
            runpy.run_path(str(HERE/'qualify_v2.py'),run_name='__main__')
        except FirstBuildBoundary:
            reached=True
        finally:
            subprocess.run=old_run
        assert reached,'actual entry did not reach first-build boundary'
        assert EVIDENCE.is_dir() and not (EVIDENCE/'COMMANDS.json').exists()
        restored=json.loads((EVIDENCE/'RESTORATION.json').read_text())
        assert restored['exact_normal_bytes'] is True and len(restored['bindings'])==381
        assert not subprocess.check_output(['git','diff','--name-only'],cwd=ROOT).strip()
        shutil.rmtree(EVIDENCE)
    print(json.dumps(dict(state='SYNTHETIC_ENTRY_REACHED_FIRST_BUILD_BOUNDARY',source_bindings=381,
        synthetic_git_and_provider=True,synthetic_readiness=True,real_readiness_auditor=True,
        behavioral_commands_invoked=0,formal_runs=0),indent=2))


if __name__=='__main__':main()
