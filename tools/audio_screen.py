"""Screen generated sound takes numerically (no listening): converts FLAC->WAV (16-bit) and prints centroid/tonality.
Usage: /data/venv/bin/python tools/audio_screen.py <in_dir> [--wav-out <dir>]"""
import sys, glob, wave, numpy as np, av
def load(f):
    c = av.open(f); st = c.streams.audio[0]; ch = st.channels; sr = st.rate
    fr = [a.to_ndarray() for a in c.decode(audio=0)]; planar = st.format.is_planar if st.format else False; c.close()
    x = np.concatenate(fr, axis=1)
    x = (x.mean(0) if planar else x.reshape(-1, ch).mean(1)).astype(np.float32)
    if np.abs(x).max() > 1.5: x = x / 32768.0
    return x, sr
def save(f, x, sr):
    with wave.open(f, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
if __name__ == "__main__":
    d = sys.argv[1]; out = sys.argv[sys.argv.index("--wav-out") + 1] if "--wav-out" in sys.argv else None
    print("name                         dur centroidHz flatness tonalPeak peak")
    for f in sorted(glob.glob(d + "/*.flac")):
        x, sr = load(f); S = np.abs(np.fft.rfft(x * np.hanning(len(x)))) + 1e-9; fr = np.fft.rfftfreq(len(x), 1 / sr)
        print("%-28s %4.1f %8.0f %8.3f %8.0f %5.2f" % (f.split("/")[-1][3:-11], len(x) / sr, (S * fr).sum() / S.sum(), np.exp(np.log(S).mean()) / S.mean(), S.max() / S.mean(), np.abs(x).max()))
        if out: save(f"{out}/{f.split('/')[-1][3:-11]}.wav", x, sr)
