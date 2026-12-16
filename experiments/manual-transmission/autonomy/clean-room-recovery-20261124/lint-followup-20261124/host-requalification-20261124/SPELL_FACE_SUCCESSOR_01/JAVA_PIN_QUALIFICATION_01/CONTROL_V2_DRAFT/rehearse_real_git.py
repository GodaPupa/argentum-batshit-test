"""Run the versioned qualifier against unreferenced synthetic Git objects.

No refs, reservations, hosted runs or actual build commands are created. HEAD
and provider environment values are simulated; all Git object reads are real.
"""
from pathlib import Path
import json
import os
import runpy
import shutil
import subprocess
import tempfile
import rehearse_entrypoint as r
import synthetic_git_fixture as fixture


def main():
    assert not r.EVIDENCE.exists()
    assert not subprocess.check_output(['git','diff','--name-only'],cwd=r.ROOT).strip()
    f=fixture.create();e=f['envelope']
    r.FIRST,r.VALIDATION,r.EVENT=f['first'],f['validation'],f['event']
    r.RUN,r.JOB=fixture.RUN,fixture.JOB
    original_git=r.verifier.git
    def git(*args):
        return f['validation'] if args==('rev-parse','HEAD') else original_git(*args)
    r.verifier.git=git
    old_run=subprocess.run
    class BeforeFirstBuild(BaseException):pass
    def trap(argv,*args,**kwargs):
        if isinstance(argv,(list,tuple)) and argv and argv[0]=='scripts/gradle-locked':raise BeforeFirstBuild()
        return old_run(argv,*args,**kwargs)
    with tempfile.TemporaryDirectory(prefix='manual-v2-real-git-') as location:
        tmp=Path(location);r.readiness(tmp,e,f['files'])
        os.environ.update(RUNNER_TEMP=str(tmp),GITHUB_ACTIONS='true',GITHUB_REPOSITORY='GodaPupa/argentum-batshit-test',
            GITHUB_REF='refs/heads/'+r.verifier.CLEAN_BRANCH,GITHUB_EVENT_NAME='push',GITHUB_SHA=f['event'],
            GITHUB_RUN_ID=fixture.RUN,GITHUB_RUN_ATTEMPT='1',GITHUB_RUN_NUMBER='3',GITHUB_JOB='verify')
        subprocess.run=trap;reached=False
        try:
            runpy.run_path(str(r.HERE/'qualify_v2.py'),run_name='__main__')
        except BeforeFirstBuild:reached=True
        finally:subprocess.run=old_run
        assert reached,'actual versioned qualifier did not reach first build'
        assert r.EVIDENCE.is_dir() and not (r.EVIDENCE/'COMMANDS.json').exists()
        restored=json.loads((r.EVIDENCE/'RESTORATION.json').read_text())
        assert restored['exact_normal_bytes'] is True and len(restored['bindings'])==381
        assert not subprocess.check_output(['git','diff','--name-only'],cwd=r.ROOT).strip()
        shutil.rmtree(r.EVIDENCE)
    print(json.dumps(dict(state='SYNTHETIC_REAL_GIT_ENTRY_FIRST_BUILD_BOUNDARY_PASS',
        synthetic_git_objects=True,refs_updated=0,provider_environment='SYNTHETIC',
        git_head_override='SYNTHETIC_VALIDATION_ONLY',historical_proofs='REAL',
        source_bindings=381,synthetic_readiness=True,real_readiness_auditor=True,
        behavioral_commands=0,formal_runs=0),indent=2))


if __name__=='__main__':main()
