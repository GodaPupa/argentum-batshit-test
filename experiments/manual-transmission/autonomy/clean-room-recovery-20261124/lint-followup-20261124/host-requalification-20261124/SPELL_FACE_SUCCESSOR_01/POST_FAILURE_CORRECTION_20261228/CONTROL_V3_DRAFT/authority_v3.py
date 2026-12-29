"""Authority and source checks for the separate post-failure qualification."""
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

BASELINE = 'bc12e943a587dd3d54175dc6d616b8e6101f205d'
AUTH_COMMIT = 'e80a40645f1ff845dfddb5e3c74a2ff18914065e'
OLD_SOURCE = 'dd29030c432e91018c88e693823a7bb46684d224'
OLD_SOURCE_TREE = '7bc43997be4b9c6facc0a584525cc3b0b0991384'
OLD_PINS_BLOB = '1110093bc3b41c301f1e157ac3e0d81bf18e2597'
NAMESPACE = ('experiments/manual-transmission/autonomy/clean-room-recovery-20261124/'
             'lint-followup-20261124/host-requalification-20261124')
POST = NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/POST_FAILURE_CORRECTION_20261228'
CONTROL_DIR = POST + '/CONTROL_V3_DRAFT'
PROPOSAL = (NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/JAVA_PIN_QUALIFICATION_01/'
            'DIAGNOSIS_01/DISPLAY_CORRECTION_PROPOSAL')
OLD_RECEIPT = NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/JAVA_PIN_QUALIFICATION_01/RECEIVED_CI_01'
OLD_READBACK = NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/JAVA_PIN_QUALIFICATION_01/INDEPENDENT_READBACK.json'
RECORD = 'experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114'
PINS_PATH = RECORD + '/CANDIDATE_PINS.json'
PRODUCTION = 'rules-engine/src/main/kotlin/com/wingedsheep/engine/legalactions/enumerators/CastFromZoneEnumerator.kt'
TEST = 'mtg-sets/2026/tests/src/test/kotlin/com/wingedsheep/engine/scenarios/InsideInformationScenarioTest.kt'
BRANCH = 'manual-transmission/clean-room-recovery-20261124'
EPOCH = 'manual-host-requalification-20261124-01'
ATTEMPT_ID = EPOCH + '/post-failure-ci-20261228-01'
WORKFLOW = '.github/workflows/manual-candidate02-postfailure-20261228.yml'
NEW_IDENTITY = ('mtg-sets/2026/tests\tcom.wingedsheep.engine.scenarios.'
                'InsideInformationScenarioTest\ta free cast still displays and pays a mana tax as well as life')
CONTROL_FILES = ('authority_v3.py', 'verify_dispatch_v3.py', 'qualify_v3.py',
                 'hosted_runtime_v3.py', 'receive_v3.py', 'immutable_readback_v3.py',
                 'qualification_ledger_v3.py', 'receipt_ledger_v3.py', 'audit_v3.py',
                 'INVENTORY_V3.json', 'READINESS_CONTRACT_V3.json', 'CI_ACTIVATION_V3.yml')
BASE_FREEZE_KEYS = {'source', 'source_tree', 'source_basis', 'candidate_index', 'binding_count',
                    'candidate_pins_blob', 'inventory_sha256', 'authorization_sha256',
                    'ordinary_total', 'ordinary_skips', 'new_identity'}
FREEZE_EXTENSION_KEYS = {'validation', 'validation_tree', 'workflow_path', 'workflow_blob',
                         'workflow_sha256', 'source_freeze_sha256', 'run_number', 'control_files',
                         'readiness_contract_sha256', 'readiness_helper_sha256'}


def _oid(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{40}', value) is not None


def _verify_exact_patch(v, first, source):
    """Apply the immutable proposal to a scratch copy, never the repository."""
    with tempfile.TemporaryDirectory(prefix='manual-post-failure-patch-proof-') as tmp:
        root = Path(tmp)
        for path in (PRODUCTION, TEST):
            dst = root / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(v.raw(OLD_SOURCE, path))
        for patch in ('CAST_DISPLAY.patch', 'FOCUSED_TESTS.patch'):
            before = v.raw(BASELINE, PROPOSAL + '/' + patch)
            v.check(v.raw(first, PROPOSAL + '/' + patch) == before, 'preserved proposed patch')
            result = subprocess.run(['git', 'apply', '--check', '-'], cwd=root, input=before,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            v.check(result.returncode == 0, 'proposal must apply exactly in scratch')
            result = subprocess.run(['git', 'apply', '-'], cwd=root, input=before,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            v.check(result.returncode == 0, 'proposal scratch application')
        for path in (PRODUCTION, TEST):
            v.check((root / path).read_bytes() == v.raw(source, path), 'exact proposed source ' + path)


def validate_authority(v, envelope):
    """Authenticate the new single reservation while preserving the spent one."""
    check, raw, git, digest = v.check, v.raw, v.git, v.digest
    scope = dict(recovery_id=EPOCH, branch=BRANCH, attempt=1,
                 attempt_id=ATTEMPT_ID, candidate_index='02')
    check(envelope.get('post_failure_qualification') == scope and
          type(envelope['post_failure_qualification']['attempt']) is int, 'v3 exclusive attempt identity')
    check(not ({'clean_room', 'lint_followup', 'host_requalification', 'spell_face_successor',
                'java_pin_qualification'} & set(envelope)), 'v3 exclusive authority')
    first, source, validation, event = (envelope[k] for k in ('first_parent', 'source', 'validation', 'event'))
    check(all(_oid(x) for x in (first, source, validation, event)), 'v3 immutable Git identities')
    q = envelope['qualification']
    check(set(q) == BASE_FREEZE_KEYS | FREEZE_EXTENSION_KEYS, 'v3 exact qualification fields')
    current = json.loads(raw(first, NAMESPACE + '/CURRENT.json'))
    previous = json.loads(raw(BASELINE, NAMESPACE + '/CURRENT.json'))
    check(set(current) == set(previous) | {'post_failure_qualification_20261228'}, 'v3 ledger schema')
    for key in set(previous) - {'updated_utc'}:
        check(current[key] == previous[key], 'v3 preserve previous ledger ' + key)
    check(current['owner'] == current['lease']['owner'] == v.HOST_OWNER and
          current['lease']['sole_source_writer'] is True and
          current['lease']['scheduled_executor_enabled'] is False and
          current['lease']['writable_ref'] == 'refs/heads/' + BRANCH, 'v3 sole writer and disabled scheduler')
    check(current['admitted'] is False and current['safeguards']['phase2_games'] ==
          current['safeguards']['phase2_seeds'] == 0, 'v3 no admission or Phase 2 gameplay')
    prior = current['java_pin_qualification_01']
    check(prior['state'] == 'ORIGINAL_HOSTED_FAILURE_EVIDENCE_READBACK_VERIFIED' and
          prior['hosted_activations_authorized'] == prior['hosted_activations'] == 1 and
          prior['qualification_starts'] == prior['qualification_completions'] == 1 and
          prior['activation']['run_id'] == 50243601761 and prior['admitted'] is False,
          'v3 prior one-run grant remains spent and failed')
    check(git('rev-parse', first + ':' + OLD_RECEIPT) == git('rev-parse', BASELINE + ':' + OLD_RECEIPT),
          'v3 original failure receipt subtree preserved')
    old_readback = raw(first, OLD_READBACK)
    check(old_readback == raw(BASELINE, OLD_READBACK) and
          digest(old_readback) == '6fd8961f1285f24d65e0349ac19a444a9e0e216c6c26e4ede69fe30fbd5a53da' and
          json.loads(old_readback)['complete_failure_evidence_readback'] is True,
          'v3 original failure readback preserved')
    grant_bytes = raw(AUTH_COMMIT, POST + '/AUTHORIZATION.json')
    check(raw(first, POST + '/AUTHORIZATION.json') == grant_bytes and
          digest(grant_bytes) == q['authorization_sha256'], 'v3 exact new grant')
    grant = json.loads(grant_bytes)
    check(grant['state'] == 'AUTHORIZED_PREPARATION' and grant['attempt_id'] == ATTEMPT_ID and
          grant['frozen_candidate_02_predecessor'] == OLD_SOURCE and grant['prior_hosted_run'] == 50243601761 and
          grant['new_hosted_activations_authorized'] == 1 and grant['new_hosted_activations'] == 0 and
          grant['qualification_starts'] == grant['qualification_completions'] == 0 and
          grant['admitted'] is False, 'v3 separate unspent grant')
    original_new = json.loads(raw(AUTH_COMMIT, NAMESPACE + '/CURRENT.json'))['post_failure_qualification_20261228']
    new = current['post_failure_qualification_20261228']
    check(set(new) == set(original_new) | {'source_freeze', 'control_rehearsal', 'pre_dispatch'},
          'v3 exact reservation fields')
    for key in set(original_new) - {'state', 'hosted_activation_reservations'}:
        check(new[key] == original_new[key], 'v3 preserved new-grant field ' + key)
    check(new['state'] == 'QUALIFICATION_RESERVED' and new['attempt_id'] == ATTEMPT_ID and
          new['hosted_activations_authorized'] == new['hosted_activation_reservations'] == 1 and
          new['hosted_activations'] == new['qualification_starts'] == new['qualification_completions'] == 0 and
          new['admitted'] is False and new['source_freeze'] == q, 'v3 single unspent reservation')
    check(all(type(new[k]) is int for k in ('hosted_activations_authorized', 'hosted_activation_reservations',
          'hosted_activations', 'qualification_starts', 'qualification_completions')), 'v3 strict counters')
    check(q['source'] == source and q['source_basis'] == OLD_SOURCE and q['candidate_index'] == '02' and
          q['binding_count'] == 382 and q['ordinary_total'] == 19447 and q['ordinary_skips'] == 43 and
          q['new_identity'] == NEW_IDENTITY, 'v3 corrected Candidate 02 identity and inventory')
    check(git('rev-parse', OLD_SOURCE + '^{tree}') == OLD_SOURCE_TREE and
          git('rev-parse', OLD_SOURCE + ':' + PINS_PATH) == OLD_PINS_BLOB and
          git('show', '-s', '--format=%P', source) == OLD_SOURCE, 'v3 immutable predecessor and sole successor')
    check(set(git('diff', '--name-only', OLD_SOURCE, source).splitlines()) == {PRODUCTION, TEST, PINS_PATH},
          'v3 exact source correction paths')
    _verify_exact_patch(v, first, source)
    old = json.loads(raw(OLD_SOURCE, PINS_PATH)); pins_bytes = raw(source, PINS_PATH)
    pins = json.loads(pins_bytes)
    check(set(pins) == set(old) | {'post_failure_successor'} and
          all(pins[k] == val for k, val in old.items() if k != 'bindings'), 'v3 historical pin metadata')
    check(set(pins['bindings']) == set(old['bindings']) | {TEST} and len(pins['bindings']) == 382 and
          {p for p in old['bindings'] if old['bindings'][p] != pins['bindings'][p]} == {PRODUCTION},
          'v3 exact pin additions and changed values')
    expected_meta = dict(state='AUTHORIZED_SOURCE_CORRECTION', predecessor=OLD_SOURCE,
                         authorization_commit=AUTH_COMMIT, candidate_index='02', baseline_bindings=381,
                         binding_count=382, changed_binding=PRODUCTION, added_binding=TEST,
                         ordinary_baseline=19429, prior_additive=17, new_additive=1, ordinary_total=19447,
                         historical_skips=43, new_identity=NEW_IDENTITY, qualification_limit=1)
    check(pins['post_failure_successor'] == expected_meta, 'v3 exact source metadata')
    check(git('rev-parse', source + '^{tree}') == q['source_tree'] and
          git('rev-parse', source + ':' + PINS_PATH) == q['candidate_pins_blob'], 'v3 source tree and pins blob')
    for path, pin in pins['bindings'].items():
        data = raw(source, path)
        check(pin == {'sha256': digest(data), 'bytes': len(data)}, 'v3 source binding ' + path)
        check((v.ROOT / path).read_bytes() == data, 'v3 checkout binding ' + path)
    check(not git('diff', '--name-only').strip(), 'v3 tracked checkout clean')
    check(git('merge-base', '--is-ancestor', source, first) == '' and
          git('merge-base', '--is-ancestor', BASELINE, first) == '', 'v3 source and historical lineage')
    changed = set(git('diff', '--name-only', BASELINE, first).splitlines())
    allowed = {PRODUCTION, TEST, PINS_PATH, NAMESPACE + '/CURRENT.json'}
    check(all(path in allowed or path.startswith(POST + '/') for path in changed),
          'v3 only authorized carrier changes')
    check(git('show', '-s', '--format=%P', event).split() == [first, validation] and
          git('show', '-s', '--format=%P', validation) == source, 'v3 exact event and validation parents')
    expected_validation = {WORKFLOW} | {CONTROL_DIR + '/' + name for name in CONTROL_FILES}
    check(set(git('diff', '--name-only', source, validation).splitlines()) == expected_validation and
          git('diff', '--name-only', first, event) == WORKFLOW, 'v3 exact workflow-only activation')
    check(q['validation'] == validation and git('rev-parse', validation + '^{tree}') == q['validation_tree'] and
          q['workflow_path'] == WORKFLOW, 'v3 validation and workflow identity')
    workflow = raw(first, CONTROL_DIR + '/CI_ACTIVATION_V3.yml')
    check(raw(validation, WORKFLOW) == raw(event, WORKFLOW) == workflow and
          git('rev-parse', event + ':' + WORKFLOW) == q['workflow_blob'] and
          digest(workflow) == q['workflow_sha256'], 'v3 exact workflow bytes')
    freeze = raw(first, POST + '/SOURCE_FREEZE_V3.json')
    frozen = json.loads(freeze)
    check(digest(freeze) == q['source_freeze_sha256'] and
          frozen == {'schema': 'manual-transmission/post-failure-source-freeze/v1',
                     'qualification': {k: q[k] for k in BASE_FREEZE_KEYS}}, 'v3 exact source freeze')
    check(set(q['control_files']) == set(CONTROL_FILES), 'v3 exact versioned control set')
    for name in CONTROL_FILES:
        path = CONTROL_DIR + '/' + name
        item = q['control_files'][name]
        data = raw(first, path)
        check(set(item) == {'sha256', 'blob'} and digest(data) == item['sha256'] and
              git('rev-parse', first + ':' + path) == item['blob'] and raw(validation, path) == data,
              'v3 immutable control ' + name)
    check(q['inventory_sha256'] == q['control_files']['INVENTORY_V3.json']['sha256'] and
          q['readiness_contract_sha256'] == q['control_files']['READINESS_CONTRACT_V3.json']['sha256'] and
          q['readiness_helper_sha256'] == q['control_files']['hosted_runtime_v3.py']['sha256'],
          'v3 inventory and readiness controls bound')
    rehearsal = new['control_rehearsal']
    check(rehearsal['state'] == 'PASS' and rehearsal['synthetic_only'] is True and
          rehearsal['formal_runs'] == 0 and rehearsal['control_sha256'] ==
          {name: q['control_files'][name]['sha256'] for name in CONTROL_FILES}, 'v3 rehearsed controls')
    pred = new['pre_dispatch'];pred_bytes = raw(first, pred['path'])
    check(pred['path'] == POST + '/PRE_DISPATCH.json' and digest(pred_bytes) == pred['sha256'],
          'v3 pre-dispatch report identity')
    report = json.loads(pred_bytes)
    check(report['state'] == 'PASS' and report['source'] == source and report['source_tree'] == q['source_tree'] and
          report['ordinary_total'] == 19447 and report['historical_skips'] == 43 and
          report['new_identity'] == NEW_IDENTITY and report['binding_count'] == 382 and
          report['hosted_activations'] == 0 and report['admitted'] is False, 'v3 complete pre-dispatch report')
    check(report['focused'] == {'inside_information': 4, 'woe': 13, 'adventure': 17, 'surge': 20} and
          report['controls'] == {'inventory': 'PASS', 'historical_evidence': 'PASS',
                                 'source_integrity': 'PASS', 'mutation_structure': 'PASS',
                                 'readiness_derivation': 'PASS', 'control_rehearsal': 'PASS'},
          'v3 required focused and control checks')
    check(type(q['run_number']) is int and q['run_number'] == 1 and
          type(envelope['job_id']) is int and envelope['job_id'] > 0 and
          isinstance(envelope['run'], str) and re.fullmatch(r'[1-9][0-9]*', envelope['run']) is not None and
          type(envelope['attempt']) is int and envelope['attempt'] == 1, 'v3 provider run and attempt')
    v.verify_spell_face_source_draft(OLD_SOURCE)
    v.verify_host_successor('9ae883029afe28e1969179b00343e2ebafc836e8')
    return current


def validate_runtime_environment(v, envelope):
    q = envelope['qualification']
    expected = dict(GITHUB_ACTIONS='true', GITHUB_REPOSITORY='GodaPupa/argentum-batshit-test',
                    GITHUB_REF='refs/heads/' + BRANCH, GITHUB_EVENT_NAME='push',
                    GITHUB_SHA=envelope['event'], GITHUB_RUN_ID=envelope['run'], GITHUB_RUN_ATTEMPT='1',
                    GITHUB_RUN_NUMBER=str(q['run_number']), GITHUB_JOB='verify')
    v.check(all(os.environ.get(k) == val for k, val in expected.items()), 'v3 actual hosted environment')
    v.check(v.git('rev-parse', 'HEAD') == envelope['validation'], 'v3 exact validation checkout')


def validate_readiness(v, envelope):
    validate_runtime_environment(v, envelope)
    first, q = envelope['first_parent'], envelope['qualification']
    runtime = Path(os.environ['RUNNER_TEMP']) / 'manual-host-requalification-runtime'
    helper = Path(os.environ['RUNNER_TEMP']) / 'manual-host-requalification-tools' / 'hosted_runtime.py'
    helper_bytes = v.raw(first, CONTROL_DIR + '/hosted_runtime_v3.py')
    v.check(helper.is_file() and not helper.is_symlink() and helper.read_bytes() == helper_bytes and
            v.digest(helper_bytes) == q['readiness_helper_sha256'], 'v3 exact readiness helper')
    contract = v.raw(first, CONTROL_DIR + '/READINESS_CONTRACT_V3.json')
    v.check((runtime / 'READINESS_CONTRACT.json').read_bytes() == contract and
            v.digest(contract) == q['readiness_contract_sha256'], 'v3 exact readiness contract')
    v.check(json.loads((runtime / 'RECOVERY_EVENT.json').read_bytes()) == envelope, 'v3 exact runtime envelope')
    jobs = json.loads((runtime / 'GITHUB_JOB_DISCOVERY.json').read_bytes())
    matching = [j for j in jobs['jobs'] if j['name'] == 'verify' and
                j['run_id'] == int(envelope['run']) and j['head_sha'] == envelope['event'] and
                j['id'] == envelope['job_id'] and j['status'] == 'in_progress']
    v.check(jobs['total_count'] == 1 and len(matching) == 1, 'v3 original provider job discovery')
    spec = importlib.util.spec_from_file_location('_manual_v3_readiness', helper)
    v.check(spec is not None and spec.loader is not None, 'v3 readiness auditor import')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    result = module.audit_readiness(runtime, json.loads(contract), envelope)
    v.check(isinstance(result, dict) and result.get('state') == 'READINESS_AUDIT_PASS', 'v3 hosted readiness passed')
