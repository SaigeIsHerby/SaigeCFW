"""Original SaigeCFW menu loops. Usage: make_music.py <output folder>
Writes 16 kHz 16-bit mono PCM WAV (44-byte header), the format the DSi menu reads.
Every tail wraps round to the start, so each file loops without a gap."""
import sys, wave, numpy as np
SR = 16000
NAMES = {'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'Bb':10,'B':11}
def freq(n):
    return 440 * 2 ** ((NAMES[n[:-1]] + 12 * (int(n[-1]) + 1) - 69) / 12)

def tone(f, dur, kind):
    rel = {'bell': 1.6, 'pad': 0.9, 'bass': 0.15, 'pluck': 0.25, 'lead': 0.2}[kind]
    t = np.arange(int((dur + rel) * SR)) / SR
    def partials(ps):
        return sum(a * np.sin(2*np.pi*f*m*t) * np.exp(-t*d) for m, a, d in ps if f*m < SR*0.45)
    if kind == 'bell':
        x, att = partials([(1,1,2.0),(2,.35,3.5),(3.01,.12,5),(4.2,.07,8)]), .004
    elif kind == 'pad':
        x = sum(np.sin(2*np.pi*f*d*t) for d in (.997, 1, 1.003)) / 3; att = .5
    elif kind == 'bass':                       # soft triangle
        x, att = partials([(1,1,.6),(3,-.11,1),(5,.04,1)]), .015
    elif kind == 'pluck':                      # rounded square
        x, att = partials([(1,1,7),(3,.33,10),(5,.2,14),(7,.1,18)]), .003
    else:                                      # lead: chip-like, gentle
        x = partials([(1,1,1.2),(3,.2,2),(5,.08,3)]); att = .012
    env = np.minimum(1, t / att) * np.clip((dur + rel - t) / rel, 0, 1)
    return x * env

class Song:
    def __init__(s, bpm, bars):
        s.beat = 60 / bpm; s.n = int(round(bars * 4 * s.beat * SR))
        s.dry = np.zeros(s.n); s.send = np.zeros(s.n)
    def add(s, start, length, note, kind, vol, echo=0.0):
        x = tone(freq(note), length * s.beat, kind) * vol
        i = (int(round(start * s.beat * SR)) + np.arange(len(x))) % s.n
        np.add.at(s.dry, i, x); np.add.at(s.send, i, x * echo)
    def tick(s, start, vol, rng):
        x = np.diff(rng.standard_normal(int(.05*SR) + 1)) * np.exp(-np.arange(int(.05*SR)) / SR * 90) * vol
        np.add.at(s.dry, (int(round(start*s.beat*SR)) + np.arange(len(x))) % s.n, x)
    def save(s, path, delay_beats):
        out = s.dry.copy(); d = int(delay_beats * s.beat * SR)
        for k in range(1, 6):
            out += np.roll(s.send, k * d) * 0.5 ** (k - 1)
        out *= 10 ** (-18 / 20) / np.sqrt(np.mean(out ** 2))
        out *= min(1, 0.89 / np.abs(out).max())
        with wave.open(path, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((out * 32767).astype('<i2').tobytes())
        print(path, round(s.n / SR, 1), 's, peak', round(np.abs(out).max(), 2),
              'rms', round(20*np.log10(np.sqrt(np.mean(out**2))), 1), 'dB')

def dreamy(path):
    s = Song(72, 16)
    chords = [('C2',['E3','G3','B3']), ('A1',['C3','E3','G3']), ('F2',['A3','C4','E4']), ('G1',['C3','D3','G3']),
              ('C2',['E3','G3','B3']), ('E2',['G3','B3','D4']), ('F2',['A3','C4','E4']), ('G1',['B2','D3','G3'])]
    # melody per bar: (beat, note, length)
    mel = [[(0,'E5',1.5),(1.5,'G5',.5),(2,'B5',2)], [(0,'A5',1),(1,'G5',1),(2,'E5',2)],
           [(0,'C5',1.5),(1.5,'E5',.5),(2,'A5',1),(3,'G5',1)], [(0,'D5',3)],
           [(0,'E5',1.5),(1.5,'G5',.5),(2,'C6',2)], [(0,'B5',1),(1,'G5',1),(2,'D5',2)],
           [(0,'E5',1),(1,'A5',1),(2,'C6',1),(3,'B5',1)], [(0,'G5',3)]]
    for bar in range(16):
        root, notes = chords[bar % 8]; t = bar * 4
        s.add(t, 2.6, root, 'bass', .55); s.add(t + 3, .8, root, 'bass', .3)
        for n in notes: s.add(t, 3.8, n, 'pad', .13)
        for beat, n, ln in mel[bar % 8]: s.add(t + beat, ln, n, 'bell', .28, echo=.35)
        if bar >= 8:                            # second time round: soft twinkles
            for k, n in enumerate(notes):
                s.add(t + 1 + k + .5, .25, n[:-1] + str(int(n[-1]) + 2), 'bell', .07, echo=.5)
    s.save(path, .75)

def bouncy(path):
    s = Song(100, 16); rng = np.random.default_rng(7)
    chords = [('F2',['F4','A4','C5']), ('D2',['D4','F4','A4']), ('Bb1',['D4','F4','A#4']), ('C2',['E4','G4','C5'])]
    mel = [[(0,'A5',.75),(.75,'C6',.75),(1.5,'A5',.5),(2,'F5',1.5)],
           [(0,'F5',.75),(.75,'A5',.75),(1.5,'F5',.5),(2,'D5',1.5)],
           [(0,'D5',.5),(.5,'F5',.5),(1,'A#5',1),(2,'A5',1),(3,'F5',1)],
           [(0,'G5',2),(2.5,'E5',.5),(3,'G5',.5)],
           [(0,'A5',.75),(.75,'C6',.75),(1.5,'D6',.5),(2,'C6',1.5)],
           [(0,'A5',.75),(.75,'F5',.75),(1.5,'A5',.5),(2,'D5',1.5)],
           [(0,'F5',1),(1,'A#5',1),(2,'D6',1),(3,'A#5',1)],
           [(0,'C6',1.5),(1.5,'G5',.5),(2,'E5',1)]]
    for bar in range(16):
        root, notes = chords[bar % 4]; t = bar * 4
        for beat, ln, v in [(0,.8,.5),(1.5,.4,.3),(2,.8,.45),(3.5,.4,.25)]:
            s.add(t + beat, ln, root, 'bass', v)
        for k in range(8):
            s.add(t + k*.5, .3, notes[[0,1,2,1][k % 4]], 'pluck', .13 if k % 2 == 0 else .09, echo=.2)
            if k % 2: s.tick(t + k*.5, .035, rng)
        for beat, n, ln in mel[bar % 8]:
            s.add(t + beat, ln * .9, n, 'bell' if bar >= 8 else 'lead', .24 if bar >= 8 else .2, echo=.25)
    s.save(path, .75)

out = sys.argv[1]
dreamy(out + '/SaigeCFW-music-A-dreamy.wav'); bouncy(out + '/SaigeCFW-music-B-bouncy.wav')
