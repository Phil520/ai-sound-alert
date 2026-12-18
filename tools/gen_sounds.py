#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 30 个 1 秒音效（44.1kHz / 16bit / 立体声 WAV），全部纯合成，无外部素材。"""
import json
import math
import os
import wave

import numpy as np

SR = 44100
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sounds")


# ---------------------------------------------------------------- 基础工具
def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tt(dur):
    n = int(SR * dur)
    return np.arange(n) / SR


def attack(sig, ms=2.0):
    n = min(len(sig), max(1, int(SR * ms / 1000)))
    sig[:n] *= np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    return sig


def fade_out(sig, ms=15.0):
    n = min(len(sig), max(1, int(SR * ms / 1000)))
    sig[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2
    return sig


def fftconvolve(x, h):
    n = len(x) + len(h) - 1
    nfft = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(h, nfft), nfft)[:n]


def bandnoise(dur, lo, hi, seed=0):
    n = int(SR * dur)
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    X[(freqs < lo) | (freqs > hi)] = 0
    y = np.fft.irfft(X, n)
    return y / (np.max(np.abs(y)) + 1e-9)


# ---------------------------------------------------------------- 音色
def fm_bell(f, dur, ratio=3.5, index=1.8, idx_tau=0.16, amp_tau=0.3, atk=2.0, amp=1.0):
    t = tt(dur)
    mod = index * np.exp(-t / idx_tau) * np.sin(2 * np.pi * f * ratio * t)
    sig = np.sin(2 * np.pi * f * t + mod) * np.exp(-t / amp_tau)
    return fade_out(attack(sig, atk), 12) * amp


def glass(f, dur, tau=0.26, bright=1.0, amp=1.0):
    t = tt(dur)
    ratios = [1.0, 2.76, 5.40, 8.93]
    amps = [1.0, 0.42, 0.20, 0.09]
    taus = [tau, tau * 0.55, tau * 0.35, tau * 0.2]
    sig = np.zeros_like(t)
    for r, a, ta in zip(ratios, amps, taus):
        if f * r < SR * 0.45:
            sig += a * bright * np.sin(2 * np.pi * f * r * t) * np.exp(-t / ta)
    return fade_out(attack(sig, 1.2), 15) * amp


def marimba(f, dur, tau=0.2, amp=1.0):
    t = tt(dur)
    sig = np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
    if 4 * f < SR * 0.45:
        sig += 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / (tau * 0.22))
    if 10 * f < SR * 0.45:
        sig += 0.10 * np.sin(2 * np.pi * 10 * f * t) * np.exp(-t / (tau * 0.10))
    return fade_out(attack(sig, 1.5), 10) * amp


def pluck(f, dur, damp=0.996, bright=0.5, seed=0, amp=1.0):
    n = int(SR * dur)
    N = max(2, int(round(SR / f)))
    rng = np.random.default_rng(seed)
    buf = rng.uniform(-1, 1, N).astype(np.float64)
    # 初始激励低通，bright 越低越闷
    k = int((1 - bright) * 6)
    for _ in range(k):
        buf = 0.5 * (buf + np.roll(buf, 1))
    out = np.zeros(n)
    idx = 0
    for i in range(n):
        out[i] = buf[idx]
        nxt = (idx + 1) % N
        buf[idx] = damp * 0.5 * (buf[idx] + buf[nxt])
        idx = nxt
    out -= np.mean(out)
    out /= np.max(np.abs(out)) + 1e-9
    out = fade_out(attack(out, 1.0), 25)
    return out * amp


def bubble(f0, f1, dur, tau=0.045, rise_tau=0.025, amp=1.0):
    t = tt(dur)
    f = f0 + (f1 - f0) * (1 - np.exp(-t / rise_tau))
    phase = 2 * np.pi * np.cumsum(f) / SR
    sig = np.sin(phase) * np.exp(-t / tau)
    return fade_out(attack(sig, 1.2), 10) * amp


def beep(f, dur, amp=1.0, atk=4.0, rel=25.0, harmonics=(1.0, 0.0, 0.12, 0.0, 0.04)):
    t = tt(dur)
    sig = np.zeros_like(t)
    for i, a in enumerate(harmonics):
        if a and f * (i + 1) < SR * 0.45:
            sig += a * np.sin(2 * np.pi * f * (i + 1) * t)
    na = max(1, int(SR * atk / 1000))
    nr = max(1, int(SR * rel / 1000))
    env = np.ones_like(t)
    env[:na] = np.sin(np.linspace(0, np.pi / 2, na)) ** 2
    env[-nr:] = np.cos(np.linspace(0, np.pi / 2, nr)) ** 2
    return sig * env * amp


def sine_glide(f0, f1, dur, curve=1.0, amp=1.0, harmonics=(1.0,)):
    t = tt(dur)
    k = (t / dur) ** curve
    f = f0 * (f1 / f0) ** k
    phase = 2 * np.pi * np.cumsum(f) / SR
    sig = sum(a * np.sin((i + 1) * phase) for i, a in enumerate(harmonics) if a)
    return sig * amp


def pad_chord(freqs, dur, tau=0.5, swell=0.1, amp=1.0, detune=0.003):
    t = tt(dur)
    sig = np.zeros_like(t)
    for f in freqs:
        for d in (-detune, 0, detune):
            sig += np.sin(2 * np.pi * f * (1 + d) * t)
    sig /= len(freqs) * 3
    env = (1 - np.exp(-t / swell)) * np.exp(-t / tau)
    return fade_out(sig * env, 30) * amp


def shaker(dur=0.14, lo=3500, hi=9000, seed=0, amp=1.0, tau=0.035):
    t = tt(dur)
    n = bandnoise(dur, lo, hi, seed)
    env = np.exp(-t / tau)
    hit = 0.6 * np.exp(-t / 0.012)  # 起音的"沙"
    return fade_out(attack(n * (env + hit), 6), 8) * amp


def woodblock(f=820, dur=0.12, tau=0.028, amp=1.0):
    t = tt(dur)
    sig = np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
    sig += 0.4 * np.sin(2 * np.pi * f * 2.42 * t) * np.exp(-t / (tau * 0.5))
    sig += 0.15 * bandnoise(dur, 1500, 5000, 7)[: len(t)] * np.exp(-t / 0.008)
    return fade_out(attack(sig, 0.8), 8) * amp


def piano(f, dur, tau=0.45, amp=1.0):
    t = tt(dur)
    sig = (np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
           + 0.45 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / (tau * 0.55))
           + 0.22 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / (tau * 0.35))
           + 0.08 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / (tau * 0.25)))
    return fade_out(attack(sig, 1.5), 20) * amp


def musicbox(f, dur, tau=0.3, amp=1.0):
    t = tt(dur)
    sig = (np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
           + 0.5 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t / (tau * 0.5))
           + 0.28 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t / (tau * 0.32))
           + 0.12 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / (tau * 0.16)))
    return fade_out(attack(sig, 1.0), 15) * amp


def tubular(f, dur, tau=0.55, amp=1.0):
    t = tt(dur)
    ratios = [0.5, 1.0, 1.19, 1.5, 2.0, 2.51, 3.0]
    amps = [0.35, 1.0, 0.45, 0.3, 0.5, 0.18, 0.12]
    taus = [tau * 1.2, tau, tau * 0.8, tau * 0.7, tau * 0.55, tau * 0.4, tau * 0.3]
    sig = np.zeros_like(t)
    for r, a, ta in zip(ratios, amps, taus):
        sig += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / ta)
    return fade_out(attack(sig, 3), 25) * amp


def whistle(f0, f1, dur, vib=6.0, depth=0.012, amp=1.0):
    t = tt(dur)
    k = t / dur
    f = f0 * (f1 / f0) ** k
    f = f * (1 + depth * np.sin(2 * np.pi * vib * t))
    phase = 2 * np.pi * np.cumsum(f) / SR
    sig = np.sin(phase) + 0.10 * np.sin(2 * phase)
    return sig * amp


def tick(dur=0.03, f=2600, tau=0.006, amp=1.0):
    t = tt(dur)
    sig = np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
    sig += 0.5 * bandnoise(dur, 2000, 7000, 3)[: len(t)] * np.exp(-t / 0.004)
    return fade_out(attack(sig, 0.5), 5) * amp


# ---------------------------------------------------------------- 混音画布
class Mix:
    def __init__(self):
        self.buf = np.zeros((SR, 2))

    def add(self, sig, start=0.0, pan=0.0, gain=1.0):
        i = int(start * SR)
        if i >= SR:
            return
        n = min(len(sig), SR - i)
        th = (pan + 1) * math.pi / 4
        gl = math.cos(th) * math.sqrt(2) * gain
        gr = math.sin(th) * math.sqrt(2) * gain
        self.buf[i:i + n, 0] += sig[:n] * gl
        self.buf[i:i + n, 1] += sig[:n] * gr

    def reverb(self, wet=0.2, tau=0.16, length=0.4, seed=11, predelay=0.008):
        n = int(SR * length)
        t = np.arange(n) / SR
        src = self.buf.copy()
        for ch in range(2):
            rng = np.random.default_rng(seed + ch)
            ir = rng.standard_normal(n) * np.exp(-t / tau)
            ir[: int(predelay * SR)] = 0
            ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
            w = fftconvolve(src[:, ch], ir)[:SR]
            self.buf[:, ch] += wet * w
        return self

    def master(self, peak=0.85):
        x = self.buf
        m = np.max(np.abs(x)) + 1e-9
        x = x / m * peak
        # 响度拉平：RMS 太低的（瞬态尖、整体偏轻）适度推高，用 tanh 软限幅兜住峰值
        rms = np.sqrt(np.mean(x ** 2)) + 1e-9
        if rms < 0.11:
            g = min(2.2, 0.125 / rms)
            x = np.tanh(x * g / 0.92) * 0.92
            m2 = np.max(np.abs(x)) + 1e-9
            x = x / m2 * max(peak, 0.88)
        # 末尾 25ms 余弦淡出，保证 1 秒整且收尾干净
        n = int(SR * 0.025)
        x[-n:] *= (np.cos(np.linspace(0, np.pi / 2, n)) ** 2)[:, None]
        # 开头 1ms 淡入防爆音
        n2 = int(SR * 0.001)
        x[:n2] *= np.linspace(0, 1, n2)[:, None]
        return x


def write_wav(path, stereo):
    pcm = np.clip(stereo, -1, 1)
    pcm = (pcm * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# ---------------------------------------------------------------- 30 个音效
def s01():
    m = Mix()
    m.add(fm_bell(midi(84), 0.95, ratio=3.5, index=1.7, idx_tau=0.12, amp_tau=0.26), 0.0, 0.0, 0.9)
    m.add(glass(midi(96), 0.6, tau=0.12, bright=0.6), 0.01, 0.15, 0.14)
    m.reverb(wet=0.18, tau=0.13)
    return m.master()


def s02():
    m = Mix()
    m.add(glass(midi(72), 0.9, tau=0.30), 0.00, -0.18, 0.85)
    m.add(glass(midi(79), 0.9, tau=0.32), 0.13, 0.18, 0.9)
    m.reverb(wet=0.22, tau=0.16)
    return m.master()


def s03():
    m = Mix()
    for i, n in enumerate([72, 76, 79]):
        m.add(marimba(midi(n), 0.7, tau=0.17), 0.0 + i * 0.085, -0.2 + i * 0.2, 0.9)
    m.reverb(wet=0.15, tau=0.12)
    return m.master()


def s04():
    m = Mix()
    m.add(glass(midi(86), 0.9, tau=0.30, bright=0.8), 0.0, -0.25, 0.8)
    m.add(glass(midi(91), 0.9, tau=0.28, bright=0.7), 0.07, 0.2, 0.6)
    m.add(glass(midi(96), 0.8, tau=0.24, bright=0.5), 0.15, 0.05, 0.5)
    m.reverb(wet=0.26, tau=0.18)
    return m.master(0.8)


def s05():
    m = Mix()
    m.add(pluck(midi(64), 0.95, damp=0.997, bright=0.55, seed=5), 0.0, -0.12, 0.9)
    m.add(pluck(midi(71), 0.95, damp=0.997, bright=0.6, seed=6), 0.11, 0.12, 0.9)
    m.reverb(wet=0.12, tau=0.12)
    return m.master(0.8)


def s06():
    m = Mix()
    t = tt(0.7)
    f0, f1 = midi(67), midi(79)
    k = np.clip(t / 0.32, 0, 1)
    k = k * k * (3 - 2 * k)
    f = f0 * (f1 / f0) ** k
    phase = 2 * np.pi * np.cumsum(f) / SR
    env = (1 - np.exp(-t / 0.04)) * np.exp(-t / 0.33)
    sig = (np.sin(phase) + 0.25 * np.sin(2 * phase) + 0.08 * np.sin(3 * phase)) * env
    sig = fade_out(sig, 40)
    m.add(sig, 0.0, 0.0, 0.75)
    m.add(glass(midi(91), 0.6, tau=0.2, bright=0.4), 0.30, 0.2, 0.18)
    m.reverb(wet=0.25, tau=0.18)
    return m.master(0.8)


def s07():
    m = Mix()
    m.add(piano(midi(84), 0.95, tau=0.42), 0.0, -0.12, 0.85)
    m.add(piano(midi(88), 0.9, tau=0.38), 0.05, 0.12, 0.55)
    m.reverb(wet=0.16, tau=0.15)
    return m.master(0.82)


def s08():
    m = Mix()
    m.add(bubble(420, 780, 0.12, tau=0.035), 0.0, -0.1, 0.55)
    m.add(bubble(560, 1010, 0.12, tau=0.035), 0.09, 0.1, 0.5)
    m.add(fm_bell(midi(88), 0.6, ratio=2.0, index=1.0, idx_tau=0.08, amp_tau=0.2), 0.18, 0.0, 0.75)
    m.reverb(wet=0.14, tau=0.12)
    return m.master(0.82)


def s09():
    m = Mix()
    m.add(woodblock(880, 0.12, tau=0.026), 0.0, -0.1, 0.95)
    m.add(woodblock(740, 0.12, tau=0.028), 0.14, 0.1, 0.9)
    m.reverb(wet=0.16, tau=0.1)
    return m.master(0.85)


def s10():
    m = Mix()
    for i, n in enumerate([72, 76, 79, 84]):
        m.add(pluck(midi(n), 0.9, damp=0.997, bright=0.65, seed=20 + i), 0.0 + i * 0.055, -0.3 + i * 0.2, 0.85)
    m.reverb(wet=0.2, tau=0.15)
    return m.master(0.82)


def s11():
    m = Mix()
    m.add(fm_bell(midi(79), 0.9, ratio=1.0, index=0.9, idx_tau=0.1, amp_tau=0.28), 0.0, -0.1, 0.75)
    m.add(piano(midi(79), 0.9, tau=0.3), 0.0, -0.1, 0.25)
    m.add(fm_bell(midi(76), 0.8, ratio=1.0, index=0.9, idx_tau=0.1, amp_tau=0.3), 0.2, 0.1, 0.75)
    m.add(piano(midi(76), 0.8, tau=0.32), 0.2, 0.1, 0.25)
    m.reverb(wet=0.2, tau=0.16)
    return m.master(0.82)


def s12():
    m = Mix()
    m.add(tick(0.03, 3000, 0.005), 0.0, 0.0, 0.6)
    m.add(fm_bell(midi(81), 0.9, ratio=2.0, index=1.3, idx_tau=0.1, amp_tau=0.26), 0.05, 0.0, 0.85)
    m.reverb(wet=0.16, tau=0.14)
    return m.master(0.84)


def s13():
    m = Mix()
    m.add(fm_bell(880, 0.5, ratio=1.0, index=1.2, idx_tau=0.12, amp_tau=0.22), 0.0, -0.05, 0.8)
    m.add(fm_bell(880, 0.5, ratio=1.0, index=1.2, idx_tau=0.12, amp_tau=0.22), 0.24, 0.05, 0.85)
    m.reverb(wet=0.28, tau=0.18)
    return m.master(0.82)


def s14():
    m = Mix()
    for i, n in enumerate([84, 88, 91]):
        m.add(beep(midi(n), 0.16, amp=0.8, atk=3, rel=40, harmonics=(1.0, 0.25, 0.1)), 0.0 + i * 0.14, -0.2 + i * 0.2, 0.75)
    m.reverb(wet=0.18, tau=0.14)
    return m.master(0.8)


def s15():
    m = Mix()
    # 第一个低，第二个高 = 问号
    m.add(bubble(520, 900, 0.16, tau=0.05), 0.0, -0.1, 0.7)
    m.add(bubble(700, 1250, 0.18, tau=0.06), 0.16, 0.1, 0.8)
    m.add(glass(midi(88), 0.6, tau=0.2, bright=0.5), 0.17, 0.1, 0.28)
    m.reverb(wet=0.22, tau=0.15)
    return m.master(0.82)


def s16():
    m = Mix()
    m.add(glass(midi(88), 0.85, tau=0.3, bright=1.0), 0.0, -0.15, 0.85)
    m.add(glass(midi(88), 0.85, tau=0.3, bright=0.9), 0.22, 0.15, 0.8)
    m.reverb(wet=0.25, tau=0.17)
    return m.master(0.8)


def s17():
    m = Mix()
    m.add(marimba(midi(79), 0.75, tau=0.18), 0.0, -0.12, 0.9)
    m.add(marimba(midi(76), 0.8, tau=0.2), 0.15, 0.12, 0.9)
    m.reverb(wet=0.16, tau=0.13)
    return m.master(0.84)


def s18():
    m = Mix()
    for i in range(3):
        m.add(beep(660, 0.09, amp=0.75, atk=3, rel=30, harmonics=(1.0, 0.0, 0.33, 0.0, 0.2)), 0.0 + i * 0.12, 0.0, 0.8)
    m.reverb(wet=0.15, tau=0.12)
    return m.master(0.78)


def s19():
    m = Mix()
    for i, g in enumerate([0.35, 0.55, 0.8, 0.6, 0.35]):
        m.add(shaker(0.14, 4000, 9500, seed=30 + i, tau=0.03), 0.0 + i * 0.065, -0.1 + 0.05 * i, g)
    m.reverb(wet=0.12, tau=0.1)
    return m.master(0.8)


def s20():
    m = Mix()
    m.add(tubular(midi(67), 0.98, tau=0.5), 0.0, 0.0, 0.85)
    m.add(glass(midi(79), 0.7, tau=0.2, bright=0.4), 0.02, 0.1, 0.16)
    m.reverb(wet=0.25, tau=0.2)
    return m.master(0.82)


def s21():
    m = Mix()
    m.add(fm_bell(midi(76), 0.45, ratio=2.0, index=1.1, idx_tau=0.1, amp_tau=0.24), 0.0, -0.08, 0.8)
    m.add(fm_bell(midi(72), 0.55, ratio=2.0, index=1.1, idx_tau=0.1, amp_tau=0.3), 0.17, 0.08, 0.85)
    m.reverb(wet=0.18, tau=0.15)
    return m.master(0.82)


def s22():
    m = Mix()
    w = whistle(880, 1560, 0.42, vib=6.5, depth=0.01)
    env = np.ones_like(w)
    na = int(SR * 0.03)
    nr = int(SR * 0.06)
    env[:na] = np.linspace(0, 1, na)
    env[-nr:] = np.cos(np.linspace(0, np.pi / 2, nr)) ** 2
    m.add(w * env, 0.0, 0.0, 0.6)
    m.add(fm_bell(midi(88), 0.5, ratio=3.0, index=1.0, idx_tau=0.1, amp_tau=0.2), 0.42, 0.0, 0.55)
    m.reverb(wet=0.22, tau=0.15)
    return m.master(0.78)


def s23():
    m = Mix()
    m.add(glass(midi(93), 0.6, tau=0.14, bright=0.8), 0.0, 0.0, 0.85)
    m.add(tick(0.03, 3200, 0.004), 0.0, 0.0, 0.35)
    m.reverb(wet=0.18, tau=0.13)
    return m.master(0.82)


def s24():
    m = Mix()
    m.add(marimba(midi(65), 0.9, tau=0.28), 0.0, -0.1, 0.8)
    m.add(fm_bell(midi(84), 0.7, ratio=2.0, index=1.2, idx_tau=0.1, amp_tau=0.26), 0.10, 0.12, 0.65)
    m.reverb(wet=0.18, tau=0.15)
    return m.master(0.84)


def s25():
    m = Mix()
    m.add(bubble(500, 900, 0.14, tau=0.04), 0.0, -0.15, 0.6)
    m.add(bubble(620, 1120, 0.14, tau=0.04), 0.10, 0.0, 0.6)
    m.add(bubble(760, 1380, 0.16, tau=0.045), 0.20, 0.15, 0.65)
    m.reverb(wet=0.22, tau=0.13)
    return m.master(0.8)


def s26():
    m = Mix()
    for i, n in enumerate([88, 91, 96]):
        m.add(musicbox(midi(n), 0.85, tau=0.13 if i < 2 else 0.3), 0.0 + i * 0.1, -0.15 + i * 0.15, 0.8 if i < 2 else 0.85)
    m.reverb(wet=0.2, tau=0.15)
    return m.master(0.82)


def s27():
    m = Mix()
    r = sine_glide(300, 1300, 0.4, curve=1.4, amp=1.0, harmonics=(1.0, 0.2))
    t = tt(0.4)
    env_r = (t / 0.4) ** 1.5
    env_r[-int(SR * 0.012):] *= np.linspace(1, 0, int(SR * 0.012))
    m.add(r * env_r, 0.0, 0.0, 0.45)
    m.add(fm_bell(midi(91), 0.6, ratio=3.5, index=1.6, idx_tau=0.1, amp_tau=0.24), 0.4, 0.0, 0.85)
    m.reverb(wet=0.16, tau=0.14)
    return m.master(0.82)


def s28():
    m = Mix()
    m.add(pad_chord([midi(60), midi(64), midi(67), midi(71), midi(74)], 0.98, tau=0.5, swell=0.09), 0.0, 0.0, 0.9)
    m.add(glass(midi(86), 0.7, tau=0.22, bright=0.5), 0.02, 0.15, 0.16)
    m.reverb(wet=0.2, tau=0.2)
    return m.master(0.78)


def s29():
    m = Mix()
    m.add(pluck(midi(74), 0.95, damp=0.997, bright=0.6, seed=41), 0.0, -0.12, 0.9)
    m.add(pluck(midi(81), 0.95, damp=0.997, bright=0.6, seed=42), 0.10, 0.12, 0.9)
    m.reverb(wet=0.14, tau=0.13)
    return m.master(0.82)


def s30():
    m = Mix()
    m.add(fm_bell(midi(79), 0.98, ratio=2.5, index=2.2, idx_tau=0.25, amp_tau=0.4), 0.0, -0.1, 0.8)
    m.add(fm_bell(midi(86), 0.98, ratio=2.5, index=1.4, idx_tau=0.2, amp_tau=0.36), 0.16, 0.15, 0.4)
    m.add(glass(midi(93), 0.9, tau=0.3, bright=0.5), 0.3, 0.0, 0.16)
    m.reverb(wet=0.38, tau=0.24, length=0.5)
    return m.master(0.8)


# ---------------------------------------------------------------- 清单
SOUNDS = [
    (1, "s01", "单音清铃", "FM 钟铃 C6，干净利落，带一点高八度闪光", "完成", s01),
    (2, "s02", "玻璃双音上行", "C5→G5 玻璃质感，柔和、有「办妥了」的释然", "完成", s02),
    (3, "s03", "木琴三连", "C-E-G 木琴琶音，自然温暖，不刺耳", "完成", s03),
    (4, "s04", "风铃三声", "高音玻璃风铃错落三响，轻盈通透", "完成", s04),
    (5, "s05", "卡林巴两音", "E4→B4 拨弦，像拇指琴，沉稳松弛", "完成", s05),
    (6, "s06", "柔和上升滑音", "390→790Hz 缓慢上滑，无攻击性，适合长时间挂机", "完成", s06),
    (7, "s07", "钢琴轻敲", "C6+E6 钢琴高音区，短促交代", "完成", s07),
    (8, "s08", "气泡完成", "两颗气泡上扬后接一声短铃，活泼轻松", "完成", s08),
    (9, "s09", "木块双响", "两声木鱼感敲击，一高一低，极简", "完成", s09),
    (10, "s10", "竖琴滑奏", "C-E-G-C 四音快速分解和弦，古典流畅", "完成", s10),
    (11, "s11", "柔和叮咚", "G5→E5 下行门铃，温润圆滑", "完成", s11),
    (12, "s12", "嗒-叮", "一声轻嗒加一声铃，极短极简", "完成", s12),
    (13, "s13", "声呐双脉冲", "880Hz 两声间隔 0.24s，清晰有存在感但不凶", "需确认", s13),
    (14, "s14", "三连提醒", "C-E-G 三声短促上行，明确要求注意", "需确认", s14),
    (15, "s15", "水滴问号", "两声上升气泡，音程似疑问语气，天然像「问你呢」", "需确认", s15),
    (16, "s16", "三角铁双击", "G6 两下，清亮穿透，适合安静环境", "需确认", s16),
    (17, "s17", "木琴下行反问", "G5→E5 下行，温和但明确", "需确认", s17),
    (18, "s18", "电子三连 beep", "660Hz 三声短音，类似设备提示", "需确认", s18),
    (19, "s19", "铃鼓轻摇", "五下沙锤渐强再收，动感强", "需确认", s19),
    (20, "s20", "管钟提醒", "G4 管钟，低沉有分量，带余韵", "需确认", s20),
    (21, "s21", "电话叮咚", "E5→C5 下行两音，经典提示感", "需确认", s21),
    (22, "s22", "口哨上扬", "880→1560Hz 上扬口哨后接一声铃，像「嘿！」", "需确认", s22),
    (23, "s23", "玻璃轻敲", "A6 玻璃一点，极轻微，几乎不打扰", "通用", s23),
    (24, "s24", "暖木加铃", "F4 木琴垫底，C6 铃在上，完整有收束感", "通用", s24),
    (25, "s25", "水滴三连", "三颗水滴渐高，自然清新", "通用", s25),
    (26, "s26", "八音盒短句", "E-G-C 三个八音盒音，俏皮", "通用", s26),
    (27, "s27", "扫频上升", "0.4s 上扫后一声铃，科技感最强", "通用", s27),
    (28, "s28", "柔和和弦铺底", "Cmaj9 轻铺，温暖大气，无明确攻击点", "通用", s28),
    (29, "s29", "双音轻拨", "D5→A5 拨弦，干净中性", "通用", s29),
    (30, "s30", "太空回响铃", "G5 长余韵铃加高八度回声，氛围感", "通用", s30),
]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    manifest = []
    for num, sid, name, desc, tag, fn in SOUNDS:
        audio = fn()
        assert audio.shape == (SR, 2), (sid, audio.shape)
        peak = float(np.max(np.abs(audio)))
        rms = float(np.sqrt(np.mean(audio ** 2)))
        fname = f"{num:02d}_{sid}.wav"
        write_wav(os.path.join(OUT_DIR, fname), audio)
        manifest.append({"num": num, "file": fname, "name": name, "desc": desc, "tag": tag,
                         "peak": round(peak, 3), "rms": round(rms, 4)})
        print(f"{num:02d} {name:<8} peak={peak:.2f} rms={rms:.3f}  {desc}")
    with open(os.path.join(OUT_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
