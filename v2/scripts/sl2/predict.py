"""Guess where a body will be a few seconds from now, from how it has moved so far. Numpy only.

Extrapolating the current motion is useless after about half a second, so this works by memory:

  1. Remember every pose (about 13 joints, RATE times a second).
  2. Find the past moment whose last second of movement looked most like the last second now.
  3. Show what came after that moment, starting from where the body is now.

So it needs no training, the time ahead can change at any moment, and it always shows a pose the
body really made. It is good when movement repeats (phrases, walking, habits). For movement it has
never seen, it is a guess: `conf` says how similar the remembered moment was, and `skill` says
how the guesses have turned out compared with assuming the body stays put.

Until there is enough memory (the time ahead + 1 s) it lets the current motion coast to a stop.
"""
import numpy as np

# MediaPipe indices of the joints we keep: nose, then left/right shoulder, elbow, wrist, hip, knee, ankle
JOINTS = (0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28)
SHOULDERS, HIPS = (1, 2), (7, 8)      # positions inside JOINTS
RATE = 15                             # poses remembered per second
LAGS = (0, 3, 6, 10, 15)              # the "last second", in ticks: what two moments are compared on
GAP = 0.5                             # s without a detection that ends a stretch of movement
MEMORY = 30 * 60                      # s kept per person; after that the oldest half is dropped
ASPECT = 16 / 9
LOOKALIKE = 0.35                      # rms joint distance (in torso lengths) at which conf is 0.37
STICK = 1.3                           # keep following one memory until another is this much better


class Track:
    """Everything remembered about one person slot."""

    def __init__(self):
        self.cap = MEMORY * RATE
        J = len(JOINTS)
        self.shape = np.zeros((self.cap, J, 2), np.float32)    # joints around the hips, in torso lengths
        self.root = np.zeros((self.cap, 2), np.float32)        # hip centre; x * ASPECT, y down
        self.size = np.zeros(self.cap, np.float32)             # torso length
        self.seg = np.full(self.cap, -1, np.int32)             # which unbroken stretch of movement
        self.feat = np.zeros((self.cap, len(LAGS) * (J + 1) * 2), np.float32)
        self.n, self.segment = 0, 0
        self.dropped = 0               # ticks thrown away, so tick numbers stay unique
        self.last = None               # (time, points) of the newest detection
        self.next_t = 0.0

    def push(self, t, pts):
        """pts (13, 2), x already * ASPECT. Resamples to RATE. Returns how many ticks were added."""
        if self.last is None or t - self.last[0] > GAP:
            self.segment += 1
            self.last, self.next_t = (t, pts), t
        t0, p0 = self.last
        added = 0
        while self.next_t <= t:
            k = 1.0 if t <= t0 else (self.next_t - t0) / (t - t0)
            self._append(p0 + (pts - p0) * k)
            self.next_t += 1 / RATE
            added += 1
        self.last = (t, pts)
        return added

    def _append(self, p):
        if self.n == self.cap:
            h = self.cap // 2
            for a in (self.shape, self.root, self.size, self.seg, self.feat):
                a[:self.cap - h] = a[h:].copy()
            self.n -= h
            self.dropped += h
        i = self.n
        root = p[list(HIPS)].mean(0)
        size = max(float(np.linalg.norm(p[list(SHOULDERS)].mean(0) - root)), 0.02)
        if i and self.seg[i - 1] == self.segment:
            size = 0.9 * self.size[i - 1] + 0.1 * size       # a bend forward is not a smaller person
        self.root[i], self.size[i], self.seg[i] = root, size, self.segment
        self.shape[i] = (p - root) / size
        if i >= LAGS[-1] and self.seg[i - LAGS[-1]] == self.segment:
            back = [i - k for k in LAGS]
            travel = (self.root[back] - root) / size * 0.5
            self.feat[i] = np.concatenate([self.shape[back], travel[:, None]], 1).ravel()
        self.n += 1


class Predictor:
    def __init__(self, people=2, horizon=5.0):
        self.tracks = [Track() for _ in range(people)]
        self.horizon = horizon
        self.follow = [None] * people      # (track, tick) of the memory each ghost is following
        self.out = [None] * people         # eased (root, shape * size)
        self.due = [[] for _ in range(people)]
        self.err = [None] * people         # running [ghost error, stay-put error]
        self.conf = [0.0] * people

    # ------------------------------------------------------------ live use
    def update(self, k, t, landmarks):
        """New detection (33, >=2; x, y in 0..1) of person k at time t.

        Returns (points (13, 2) in 0..1, conf 0..1): where the body may be `horizon` seconds on."""
        p = np.asarray(landmarks, np.float32)[list(JOINTS), :2] * (ASPECT, 1)
        tr = self.tracks[k]
        fresh = tr.last is None or t - tr.last[0] > GAP
        if fresh:
            self.follow[k] = self.out[k] = None
            self.due[k].clear()
        added = tr.push(t, p)
        if added or self.out[k] is None:
            root, body, self.conf[k] = self._guess(k, added)
            if self.out[k] is not None and self.horizon > 0:     # ease, so a change of memory is a glide, not a jump
                a = 1 - np.exp(-max(added, 1) / RATE / 0.15)
                r0, b0 = self.out[k]
                root, body = r0 + (root - r0) * a, b0 + (body - b0) * a
            self.out[k] = (root, body)
            self._score(k, root + body)
        root, body = self.out[k]
        return (root + body) / (ASPECT, 1), self.conf[k]

    def seconds(self):
        return sum(t.n for t in self.tracks) / RATE

    def skill(self, k):
        """1 = ghost always right, 0 = no better than assuming the body stays put, < 0 = worse.
        None until the first guesses have come due."""
        e = self.err[k]
        return None if e is None else 1 - e[0] / max(e[1], 1e-6)

    # ------------------------------------------------------------ the guess
    def _guess(self, k, added):
        tr = self.tracks[k]
        i, H = tr.n - 1, max(0, int(round(self.horizon * RATE)))
        root, shape, size = tr.root[i], tr.shape[i], tr.size[i]
        if H == 0:
            return root, shape * size, 1.0
        best = self._search(tr, i, H, self.follow[k], added)
        if best is None:
            return (*self._coast(tr, i, H), 0.3)
        (src, j), d = best
        self.follow[k] = (src, j + src.dropped)
        root = root + (src.root[j + H] - src.root[j]) / src.size[j] * size
        root = np.clip(root, (0.03 * ASPECT, 0.05), (0.97 * ASPECT, 0.95))
        grow = np.clip(src.size[j + H] / src.size[j], 0.6, 1.6)
        return root, src.shape[j + H] * size * grow, float(np.exp(-(d / LOOKALIKE) ** 2))

    def _search(self, tr, i, H, follow, added):
        L = LAGS[-1]
        if i < L or tr.seg[i - L] != tr.seg[i]:
            return None
        best = None
        for src in self.tracks:
            m = src.n - H                       # only moments whose future has already happened
            if m <= L:
                continue
            ok = (src.seg[L:m] == src.seg[:m - L]) & (src.seg[L:m] == src.seg[L + H:m + H])
            if not ok.any():
                continue
            diff = src.feat[L:m] - tr.feat[i]
            d = np.sqrt(np.einsum("ij,ij->i", diff, diff) / (diff.shape[1] / 2))
            d[~ok] = np.inf
            j = int(np.argmin(d))
            if best is None or d[j] < best[1]:
                best = ((src, j + L), float(d[j]))
            if follow and follow[0] is src:     # the same memory, moved on by the time that has passed
                f = follow[1] - src.dropped + added - L
                if 0 <= f < len(d) and np.isfinite(d[f]):
                    kept = ((src, f + L), float(d[f]))
                    follow = (src, follow[1], kept)
        if best and follow and len(follow) == 3 and follow[2][1] <= STICK * best[1] + 0.02:
            best = follow[2]
        return best

    @staticmethod
    def _coast(tr, i, H, tau=0.4):
        j = i - 3
        if j < 0 or tr.seg[j] != tr.seg[i]:
            return tr.root[i], tr.shape[i] * tr.size[i]
        go = tau * (1 - np.exp(-H / RATE / tau)) * RATE / 3
        body = tr.shape[i] * tr.size[i]
        return tr.root[i] + (tr.root[i] - tr.root[j]) * go, body + (body - tr.shape[j] * tr.size[j]) * go

    # ------------------------------------------------------------ how did earlier guesses turn out?
    def _score(self, k, guess):
        tr = self.tracks[k]
        i = tr.n - 1 + tr.dropped
        now = tr.root[tr.n - 1] + tr.shape[tr.n - 1] * tr.size[tr.n - 1]
        q = self.due[k]
        while q and q[0][0] <= i:
            _, g, stay = q.pop(0)
            e = np.array([np.linalg.norm(g - now, axis=1).mean(), np.linalg.norm(stay - now, axis=1).mean()])
            self.err[k] = e if self.err[k] is None else 0.99 * self.err[k] + 0.01 * e
        q.append((i + max(1, int(round(self.horizon * RATE))), guess, now))

    def set_horizon(self, seconds):
        seconds = float(np.clip(seconds, 0, 30))
        if abs(seconds - self.horizon) > 1e-3:
            self.horizon = seconds
            for q in self.due:
                q.clear()
            self.err = [None] * len(self.err)
