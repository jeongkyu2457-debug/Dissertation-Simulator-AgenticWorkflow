"""Bass separation with the KUIELab MDX-Net ONNX models (NumPy + ONNX Runtime only)."""
import os

import numpy as np

SR = 44100
N_FFT, HOP, TRIM = 16384, 1024, 8192
MODELS = ("kuielab_a_bass.onnx", "kuielab_b_bass.onnx")


class Cancelled(Exception):
    pass


class Model:
    """One network. The two models take different window lengths (dim_t)."""

    def __init__(self, path, threads):
        import onnxruntime as ort

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = threads
        self.session = ort.InferenceSession(path, opts, providers=["CPUExecutionProvider"])
        spec = self.session.get_inputs()[0]
        self.name = spec.name
        _, channels, self.dim_f, self.dim_t = spec.shape
        if channels != 4:
            raise ValueError("unexpected model input")
        self.chunk = HOP * (self.dim_t - 1)
        self.gen = self.chunk - 2 * TRIM
        self.fade = self.gen // 8
        self.window = np.hanning(N_FFT + 1)[:-1].astype(np.float32)
        norm = np.zeros(self.chunk + N_FFT, np.float32)
        for t in range(self.dim_t):
            norm[t * HOP : t * HOP + N_FFT] += self.window**2
        self.norm = np.maximum(norm, 1e-8)

    def starts(self, total):
        return range(-self.fade, total, self.gen - self.fade)

    def _stft(self, x):
        padded = np.pad(x, ((0, 0), (TRIM, TRIM)), mode="reflect")
        frames = np.lib.stride_tricks.sliding_window_view(padded, N_FFT, axis=1)[:, ::HOP]
        spec = np.fft.rfft(frames * self.window, axis=2)[:, :, : self.dim_f].transpose(0, 2, 1)
        out = np.empty((1, 4, self.dim_f, self.dim_t), np.float32)
        out[0, 0::2], out[0, 1::2] = spec.real, spec.imag
        return out

    def _istft(self, y):
        spec = np.zeros((2, self.dim_t, N_FFT // 2 + 1), np.complex64)
        spec[:, :, : self.dim_f] = (y[0, 0::2] + 1j * y[0, 1::2]).transpose(0, 2, 1)
        frames = np.fft.irfft(spec, N_FFT, axis=2).astype(np.float32) * self.window
        out = np.zeros((2, self.chunk + N_FFT), np.float32)
        for t in range(self.dim_t):
            out[:, t * HOP : t * HOP + N_FFT] += frames[:, t]
        return (out / self.norm)[:, TRIM:-TRIM]

    def run(self, mix, step_done, cancelled):
        total = mix.shape[1]
        ramp = (np.arange(self.fade, dtype=np.float32) + 1) / (self.fade + 1)
        weight = np.ones(self.gen, np.float32)
        weight[: self.fade], weight[-self.fade :] = ramp, ramp[::-1]
        out, weights = np.zeros((2, total), np.float32), np.zeros(total, np.float32)
        for start in self.starts(total):
            if cancelled():
                raise Cancelled
            left = start - TRIM
            piece = np.zeros((2, self.chunk), np.float32)
            a, b = max(0, left), min(total, left + self.chunk)
            piece[:, a - left : b - left] = mix[:, a:b]
            wave = self._istft(self.session.run(None, {self.name: self._stft(piece)})[0])[:, TRIM:-TRIM]
            a, b = max(0, start), min(total, start + self.gen)
            out[:, a:b] += wave[:, a - start : b - start] * weight[a - start : b - start]
            weights[a:b] += weight[a - start : b - start]
            step_done()
        return out / np.maximum(weights, 1e-6)


class Separator:
    def __init__(self, model_dir, threads=0):
        threads = threads or max(1, (os.cpu_count() or 2) - 1)
        self.models = [Model(os.path.join(model_dir, name), threads) for name in MODELS]

    def run(self, mix, progress=lambda p: None, cancelled=lambda: False):
        """mix: float32 array (2, samples) at 44.1 kHz. Returns the bass stem, same shape."""
        work = sum(len(m.starts(mix.shape[1])) * m.dim_t for m in self.models)
        done = 0
        out = np.zeros_like(mix)
        for model in self.models:

            def step():
                nonlocal done
                done += model.dim_t
                progress(done / work)

            out += model.run(mix, step, cancelled) / len(self.models)
        return out
