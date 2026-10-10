"""Create small personal-only recordings from the original German study scripts.

Explicit personal-use opt-in; no voice cloning, microphone, credentials or network.
Apple system voices are not automatically cleared for published redistribution.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.listening_practice import validate,script_hash


def build(destination,*,personal_use=False):
    if not personal_use:raise ValueError('Explicit personal-use authorization required')
    destination=Path(destination).resolve()
    if not destination.is_relative_to((ROOT/'output').resolve()):raise ValueError('Audio belongs inside repository output')
    if destination.exists():raise FileExistsError('Use a new personal-audio version')
    source=json.loads((ROOT/'knowledge/german-a1-b2/listening-studios.json').read_text())
    studios=source['studios']
    if validate(studios):raise ValueError(validate(studios))
    say=shutil.which('say');ffmpeg=shutil.which('ffmpeg');ffprobe=shutil.which('ffprobe')
    if not all((say,ffmpeg,ffprobe)):raise RuntimeError('Local say and FFmpeg tools are required')
    destination.mkdir(parents=True);records=[]
    voices=subprocess.check_output([say,'-v','?'],text=True)
    for studio in studios:
        if studio['voice']!='Anna' or not any(line.startswith('Anna ') and 'de_DE' in line for line in voices.splitlines()):
            raise ValueError('The declared installed German voice is unavailable')
        if not 100<=studio['rate']<=200:raise ValueError('Invalid speech rate')
        target=destination/(studio['id']+'.m4a')
        with tempfile.TemporaryDirectory(prefix='.audio-stage-',dir=destination) as temp:
            temp=Path(temp);text=temp/'script.txt';wav=temp/'voice.aiff'
            text.write_text(studio['transcript'],encoding='utf-8')
            subprocess.run([say,'-v','Anna','-r',str(studio['rate']),'-f',str(text),'-o',str(wav)],check=True,timeout=120)
            subprocess.run([ffmpeg,'-nostdin','-loglevel','error','-i',str(wav),'-map_metadata','-1','-ac','1','-ar','24000','-c:a','aac','-b:a','48k',str(target)],check=True,timeout=60)
        duration=float(subprocess.check_output([ffprobe,'-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(target)],text=True))
        if not 5<=duration<=180 or not 5000<target.stat().st_size<2*1024*1024:raise ValueError('Unexpected audio duration or size')
        records.append({'id':studio['id'],'file':target.name,'script_sha256':script_hash(studio['transcript']),
            'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'bytes':target.stat().st_size,
            'duration_seconds':duration,'voice':'Anna','words_per_minute':studio['rate'],
            'synthetic':True,'auditory_phonetic_review':'not independently certified'})
    manifest={'version':'personal-listening-audio-v1','provider':'macOS system voice',
        'rights':'personal-noncommercial-no-public-redistribution',
        'license_reference':'https://www.apple.com/legal/sla/docs/macOSTahoe.pdf, section 2F',
        'network_used':False,'microphone_used':False,'records':records}
    (destination/'audio-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path)
    p.add_argument('--personal-use',action='store_true');a=p.parse_args()
    print(json.dumps(build(a.destination,personal_use=a.personal_use),indent=2))
