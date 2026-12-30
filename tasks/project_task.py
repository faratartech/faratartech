"""Project-specific smoke checks and optional Orbit DMG inspection on macOS."""
import pathlib, platform, subprocess, tempfile, json, shutil
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports'
OUT.mkdir(exist_ok=True)
def capture(args):
    p = subprocess.run(args, capture_output=True, text=True, errors='replace', timeout=90)
    return {'command': args, 'exit_code': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr}
def main():
    report = {'platform': platform.platform(), 'machine': platform.machine(), 'python': platform.python_version(), 'checks': []}
    assert (ROOT / '.github/workflows/runnerlab.yml').is_file()
    report['checks'].append('Workflow file exists')
    dmg = ROOT / 'Orbit-0.2.4.dmg'
    if platform.system() == 'Darwin' and dmg.is_file():
        with tempfile.TemporaryDirectory() as mount:
            result = capture(['hdiutil','attach','-readonly','-nobrowse','-mountpoint',mount,str(dmg)])
            report['checks'].append(result)
            if result['exit_code'] == 0:
                try:
                    for app in pathlib.Path(mount).glob('*.app'):
                        info = app / 'Contents/Info.plist'
                        report['checks'].append(capture(['plutil','-p',str(info)]))
                        for exe in (app / 'Contents/MacOS').iterdir():
                            if exe.is_file():
                                report['checks'].append(capture(['file',str(exe)]))
                                if shutil.which('otool'):
                                    report['checks'].append(capture(['otool','-L',str(exe)]))
                finally:
                    report['checks'].append(capture(['hdiutil','detach',mount]))
    else:
        report['checks'].append('Optional Orbit DMG inspection skipped (requires macOS and DMG in repository root).')
    (OUT / 'project-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(report,indent=2,ensure_ascii=False))
if __name__ == '__main__': main()
