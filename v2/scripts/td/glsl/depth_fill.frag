// Step 5c (runs several times, uStep.x getting smaller). Trusted pixels spread their distance to
// doubtful neighbours of similar colour, so blank areas fill in but body edges hold.
// in 0: 1/Z + confidence, in 1: quad.
uniform vec4 uStep;     // x: spacing in pixels, y: colour selectivity
out vec4 fragColor;

const int R = 3;

void main()
{
    vec2 uv = vUV.st;
    vec2 px = 1.0 / vec2(textureSize(sTD2DInputs[0], 0));
    vec2 tl = vec2(0.0, 0.5);
    vec3 c0 = textureLod(sTD2DInputs[1], tl + uv * 0.5, 0.0).rgb;
    vec2 me = textureLod(sTD2DInputs[0], uv, 0.0).rg;

    float w[49], k[49];
    float sum = 0.0, conf = 0.0, vote = 0.0;
    int n = 0;
    for (int y = -R; y <= R; y++)
        for (int x = -R; x <= R; x++) {
            vec2 u = clamp(uv + vec2(x, y) * uStep.x * px, 0.5 * px, 1.0 - 0.5 * px);
            vec3 c = textureLod(sTD2DInputs[1], tl + u * 0.5, 0.0).rgb;
            vec2 s = textureLod(sTD2DInputs[0], u, 0.0).rg;
            float v = exp(-length(c - c0) * uStep.y - float(x * x + y * y) / 9.0);
            w[n] = s.r;
            k[n] = v * (s.g * s.g + 1e-4);
            sum += k[n]; conf += v * s.g; vote += v;
            n++;
        }
    // weighted median: unlike an average it never invents a distance between body and wall
    float lo = -1e6, med = me.r;
    float acc = 0.0;
    for (int i = 0; i < n; i++) {
        float next = 1e6;
        for (int j = 0; j < n; j++)
            if (w[j] > lo) next = min(next, w[j]);
        if (next > 1e5) break;
        for (int j = 0; j < n; j++)
            if (w[j] == next) acc += k[j];
        med = next; lo = next;
        if (acc >= 0.5 * sum) break;
    }
    fragColor = vec4(med, max(me.g * 0.5, conf / max(vote, 1e-6)), 0.0, 1.0);
}
