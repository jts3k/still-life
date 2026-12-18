// Step 5b. Plane sweep. For every TL pixel try uRange.z distances, evenly spaced in 1/Z. A point at
// distance Z sits at p - offset_j / Z in camera j (rig.py), so the right distance is the one where
// the views agree. Neighbours vote too, weighted by how similar their colour is (so votes do
// not leak across the edge of a body).
// in 0: depth_prep, in 1: quad.  out: R = 1/Z (1/m), G = confidence 0..1.
uniform vec4 uOffBL;    // xy: offset as a fraction of a tile * metres, x right, y down
uniform vec4 uOffTR;
uniform vec4 uOffBR;
uniform vec4 uRange;    // x: smallest 1/Z, y: largest 1/Z, z: steps, w: weight of the right cameras
out vec4 fragColor;

const int MAXN = 96;
const int R = 3;            // votes: a checkerboard of (2R+1)^2, every STEP pixels
const int STEP = 2;
const float TRUNC = 1.5;    // one bad pixel can only cost this much
const float FAR_BIAS = 0.12; // blank areas match everywhere; when in doubt, say far

// tile origins in the quad (GL: origin bottom left)
const vec2 TL = vec2(0.0, 0.5), TR = vec2(0.5, 0.5), BL = vec2(0.0, 0.0), BR = vec2(0.5, 0.0);

float diff(float ref, vec2 uv, vec2 off, float w, vec2 origin)
{
    vec2 q = uv + vec2(-off.x, off.y) * w;
    if (any(lessThan(q, vec2(0.002))) || any(greaterThan(q, vec2(0.998)))) return -1.0;   // not seen
    return min(abs(ref - textureLod(sTD2DInputs[0], origin + q * 0.5, 0.0).r), TRUNC);
}

void main()
{
    vec2 uv = vUV.st;
    vec2 px = 2.0 / vec2(textureSize(sTD2DInputs[0], 0));     // one tile pixel
    int n = clamp(int(uRange.z), 8, MAXN);
    float dw = (uRange.y - uRange.x) / float(n - 1);
    vec3 c0 = textureLod(sTD2DInputs[1], TL + uv * 0.5, 0.0).rgb;

    float cost[MAXN];
    float wt[MAXN];
    for (int i = 0; i < n; i++) { cost[i] = 0.0; wt[i] = 0.0; }
    float texture_ = 0.0, tsum = 0.0;

    for (int y = -R; y <= R; y++)
        for (int x = -R; x <= R; x++) {
            if (((x + y) & 1) != 0) continue;       // checkerboard: half the work, same reach
            vec2 d = vec2(x, y) * float(STEP);
            vec2 u = clamp(uv + d * px, 0.5 * px, 1.0 - 0.5 * px);
            vec3 c = textureLod(sTD2DInputs[1], TL + u * 0.5, 0.0).rgb;
            float v = exp(-length(c - c0) * 9.0 - dot(d, d) / 40.0);
            vec2 ref = textureLod(sTD2DInputs[0], TL + u * 0.5, 0.0).rg;
            texture_ += v * ref.g; tsum += v;
            for (int i = 0; i < n; i++) {
                float w = uRange.x + dw * float(i);
                float e = diff(ref.r, u, uOffBL.xy, w, BL);
                if (e >= 0.0) { cost[i] += v * e; wt[i] += v; }
                if (uRange.w > 0.0) {
                    float k = 0.5 * v * uRange.w;
                    e = diff(ref.r, u, uOffTR.xy, w, TR);
                    if (e >= 0.0) { cost[i] += k * e; wt[i] += k; }
                    e = diff(ref.r, u, uOffBR.xy, w, BR);
                    if (e >= 0.0) { cost[i] += k * e; wt[i] += k; }
                }
            }
        }

    int best = 0;
    float total = 0.0;
    for (int i = 0; i < n; i++) {
        // barely seen by any other camera: no evidence, so treat it as a poor match
        cost[i] = wt[i] > 0.25 * tsum ? cost[i] / wt[i] : TRUNC;
        cost[i] += FAR_BIAS * float(i) / float(n - 1);
        total += cost[i];
        if (cost[i] < cost[best]) best = i;
    }
    float second = 1e6;
    for (int i = 0; i < n; i++)
        if (abs(i - best) > 2) second = min(second, cost[i]);

    // between-steps position from a parabola through the best three costs
    float sub = 0.0;
    if (best > 0 && best < n - 1) {
        float a = cost[best - 1], b = cost[best], c = cost[best + 1];
        sub = clamp(0.5 * (a - c) / max(a - 2.0 * b + c, 1e-5), -0.5, 0.5);
    }
    float w = uRange.x + dw * (float(best) + sub);

    float m = cost[best];
    float unique = smoothstep(0.02, 0.25, (second - m) / max(second, 1e-4));   // a clear winner?
    float agree = 1.0 - smoothstep(0.45, 1.0, m);                              // do the views agree?
    float detail = smoothstep(0.004, 0.02, texture_ / max(tsum, 1e-6));        // anything to match on?
    fragColor = vec4(w, unique * agree * detail, 0.0, 1.0);
}
