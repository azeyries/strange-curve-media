import sys,json,subprocess
sys.path.insert(0,'../..')
import os
from pipeline import tts,audio
from pathlib import Path
S=["They saved this tower by digging underneath it.",
"By 1990, the Tower of Pisa leaned so far, it had to close. Experts feared it could fall.",
"Slice it open, and you see why. It stands on soft silt and clay, and the south side sank deeper.",
"Engineers stacked 600 tonnes of lead on the high side. It helped, but barely.",
"Touching the sinking side could trigger a collapse. So they went to the other one.",
"They drilled under the high side, and pulled out soil, a little at a time. The ground closed up, and the tower eased back.",
"Only half a degree. But that should keep it safe for at least 200 years.",
"So no, they didn't prop it up."]
sc=[{"narration":s} for s in S]
t=tts.narrate(sc,'af_heart',1.05,Path('voice.wav'),sentence_gap=0.2,scene_gap=0.24,lead_in=0.05,end_gap=0.35)
# clean band-limited upsample so no aliasing fizz above the voice's own range
subprocess.run("ffmpeg -v error -y -i voice.wav -af aresample=48000:filter_size=64,lowpass=f=11500 voice48.wav",shell=True,check=True)
rev=t['scenes'][5]['start']
audio.mix_v2(Path('voice48.wav'),Path('mix.wav'),t['duration'],'science',rev,seed=30)
json.dump(t,open('timing.json','w'))
print(t['duration'],t['scenes']);print(' '.join(f"{w['w']}@{w['s']}" for w in t['words']))
