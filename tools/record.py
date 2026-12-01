"""Record every phrase with Kokoro/af_heart and bundle them: <key>.bin = u32 header length + JSON{text:[offset,len]} + mp3 bytes."""
import json, os, re, struct, subprocess, sys, time
import numpy as np, phonemizer
here = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]; only = set(sys.argv[2:])
from kokoro_onnx import Kokoro
k = Kokoro(os.path.join(here, 'dl', 'model.onnx'), os.path.join(here, 'voices.npz'))
packs = json.load(open(os.path.join(here, 'packs.json'), encoding='utf-8'))
texts = list(dict.fromkeys(t for ts in packs.values() for t in ts))

# what is sent to the phonemizer instead of the visible text
SAY = {'K-A-T-E': 'K, A, T, E', 'Ms': 'miz', 'live': 'live', 'the USA': 'the U S A'}
def spoken(t):
    s = SAY.get(t, t).replace('’', "'").replace('1890', 'eighteen ninety')
    s = re.sub(r'\s—\s', '. ', s)
    return s if s[-1] in '.!?' else s + '.'
# espeak slips: wrong word class, weak form of a word said on its own, wrong stress
FIX = {'close': 'klˈoʊz.', 'live': 'lˈɪv.', 'Ms': 'mˈɪz.', 'one': 'wˈʌn.', 'her': 'hˈɜː.', 'your': 'jˈʊɹ.', 'what': 'wˈʌt.', 'he': 'hˈiː.',
       'she': 'ʃˈiː.', 'we': 'wˈiː.', 'had': 'hˈæd.', 'put on': 'pˈʊt ˈɔn.', 'get up': 'ɡˈɛt ˈʌp.', 'wallet': 'wˈɑːlɪt.', 'K-A-T-E': 'kˈeɪ, ˈeɪ, tˈiː, ˈiː.',
       'kitten': 'kˈɪtən.', 'the USA': 'ðə jˌuː ˌɛs ˈeɪ.'}
SUB = [('klˈoʊs ðə', 'klˈoʊz ðə'), ('ɛkskjˈuːs', 'ɛkskjˈuːz'), ('jˈuːzd tə', 'jˈuːst tə'), ('jˈuːz tə', 'jˈuːs tə'), ('nˈaɪntiːn', 'nˌaɪntˈiːn'),
       ('fˈɔːɹ fˈɪftiːn', 'fˈɔːɹ fɪftˈiːn'), ('ˈeɪtiːn', 'eɪtˈiːn'), ('ɡɹˈændpɛɹənts lˈaɪv', 'ɡɹˈændpɛɹənts lˈɪv'), ('wˈɔnts', 'wˈɑːnts'), ('ˈɑːlɡə', 'ˈoʊlɡə')]
# espeak IPA -> the American phoneme set the model was trained on
E2M = [('ʔn̩', 'tn'), ('n̩', 'ᵊn'), ('l̩', 'ᵊl'), ('ʔ', 't'), ('ɚɹ', 'əɹ'), ('ɚ', 'əɹ'), ('ɜːɹ', 'ɜɹ'), ('ɜː', 'ɜɹ'), ('aɪ', 'I'), ('aʊ', 'W'), ('dʒ', 'ʤ'),
       ('eɪ', 'A'), ('tʃ', 'ʧ'), ('ɔɪ', 'Y'), ('oʊ', 'O'), ('ɐ', 'ə'), ('ɾ', 'T'), ('ɪə', 'iə'), ('ː', '')]
raw = phonemizer.phonemize([spoken(t) for t in texts], 'en-us', preserve_punctuation=True, with_stress=True)
ph = {}
for t, r in zip(texts, raw):
    r = FIX.get(t, ' '.join(r.split()))
    for a, b in SUB: r = r.replace(a, b)
    for a, b in E2M: r = r.replace(a, b)
    lost = [c for c in r if c not in k.tokenizer.vocab]
    if lost: sys.exit(f'phonemes outside the vocabulary: {t!r} {r} {lost}')
    ph[t] = r
json.dump(ph, open(os.path.join(here, 'ph.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
if '--dry' in only: sys.exit()

def mp3(a):
    act = a[np.abs(a) > .02]; g = 0.11 / max(1e-4, float(np.sqrt((act ** 2).mean())))
    a = a * min(g, 0.84 / float(np.abs(a).max()))
    a = np.concatenate([np.zeros(1920), a, np.zeros(3600)])
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', 'pipe:0', '-b:a', '48k', '-map_metadata', '-1', '-write_xing', '0', '-id3v2_version', '0', '-f', 'mp3', 'pipe:1'],
                       input=(a * 32767).astype('<i2').tobytes(), capture_output=True, check=True)
    return r.stdout
clips, info, t0 = {}, {}, time.time()
for n, t in enumerate(texts):
    parts = []
    # long texts: sentence by sentence, with a natural pause
    for s in (re.findall(r'[^.!?]+[.!?]*', ph[t]) if len(ph[t]) > 180 else [ph[t]]):
        a, sr = k.create(s.strip(), 'af_heart', speed=0.8, lang='en-us', is_phonemes=True)
        if parts: parts.append(np.zeros(int(sr * .35)))
        parts.append(a)
    a = np.concatenate(parts); clips[t] = mp3(a)
    info[t] = dict(sec=round(len(a) / sr, 2), n=len(ph[t]), peak=round(float(np.abs(a).max()), 2), rms=round(float(np.sqrt((a ** 2).mean())), 3), kb=len(clips[t]))
    if n % 100 == 0: print(n, f'{time.time()-t0:.0f}s', flush=True)
json.dump(info, open(os.path.join(here, 'info.json'), 'w', encoding='utf-8'), ensure_ascii=False)
os.makedirs(out, exist_ok=True)
for key, ts in packs.items():
    head, body = {}, b''
    for t in ts: head[t] = [len(body), len(clips[t])]; body += clips[t]
    h = json.dumps(head, ensure_ascii=False, separators=(',', ':')).encode()
    open(os.path.join(out, key + '.bin'), 'wb').write(struct.pack('<I', len(h)) + h + body)
print('done', len(texts), f"{sum(i['sec'] for i in info.values())/60:.1f} min", f'{time.time()-t0:.0f}s')
