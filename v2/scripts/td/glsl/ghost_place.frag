// Step 7. Puts the generated picture back where the predicted body is, without its black background.
// in 0: the numbers (as they were when the picture was asked for), in 1: generated picture,
// in 2: guide (alpha = body shape), from the same moment as in 0.
uniform vec4 uAspect;   // as in ghost_guide.frag
uniform vec4 uKey;      // x: opacity, y: darkness to remove, z: how far it may stray from the body, w: signal 0..1
out vec4 fragColor;

float num(int row)
{
    ivec2 s = textureSize(sTD2DInputs[0], 0);
    return row < s.y ? texelFetch(sTD2DInputs[0], ivec2(s.x - 1, row), 0).r : 0.0;
}

// which figure to use. Auto: the body being followed, else whichever one is there
int pick()
{
    int who = int(uAspect.y);
    if (who < 0) {
        who = fract(num(160)) > 0.25 ? 1 : 0;       // the tracker's choice, see Bodies.send in pose_stereo.py
        if (num(who * 80 + 39) <= 0.0) who = 1 - who;
    }
    return who * 2 + (uAspect.z > 0.5 ? 0 : 1);
}

void main()
{
    int fig = pick();
    fragColor = vec4(0.0);
    if (num(fig * 40 + 39) <= 0.0) return;
    vec2 J[13];
    float V[13];
    for (int j = 0; j < 13; j++) {
        int r = fig * 40 + j * 3;
        J[j] = vec2(num(r) * uAspect.x, 1.0 - num(r + 1));
        V[j] = smoothstep(0.15, 0.5, num(r + 2));
    }
    vec2 hips = 0.5 * (J[7] + J[8]), neck = 0.5 * (J[1] + J[2]);
    // the same square as in ghost_guide.frag
    float torso = max(length(neck - hips), 0.03), reach = 0.0;
    for (int j = 0; j < 13; j++) if (V[j] > 0.5) reach = max(reach, length(J[j] - hips));
    float halfsize = max(2.3 * torso, 1.18 * reach);
    bool whole = uAspect.w > 0.5;
    vec2 q = whole ? vUV.st : (vec2(vUV.s * uAspect.x, vUV.t) - hips) / halfsize * 0.5 + 0.5;
    vec2 unit = whole ? vec2(1.0 / uAspect.x, 1.0) : vec2(0.5 / halfsize);      // picture units -> q
    if (any(lessThan(q, vec2(0.0))) || any(greaterThan(q, vec2(1.0)))) return;

    vec3 c = textureLod(sTD2DInputs[1], q, 0.0).rgb;
    float light = max(c.r, max(c.g, c.b));
    float a = smoothstep(uKey.y * 0.5, uKey.y * 1.5 + 0.001, light);
    // near the body? (the widest of a ring of samples)
    // whole picture: the figure is already in the right place, so be generous, or a late mask slices it
    float stray = uKey.z * (whole ? 3.0 : 0.6) * torso;
    float near = textureLod(sTD2DInputs[2], q, 0.0).a;
    for (int i = 0; i < 48; i++) {
        float t = float(i) * 2.39996, r = sqrt((float(i) + 0.5) / 48.0);
        near = max(near, textureLod(sTD2DInputs[2], q + r * stray * unit * vec2(cos(t), sin(t)), 0.0).a * (whole ? 1.0 - smoothstep(0.7, 1.0, r) : 1.0 - 0.6 * r));
    }
    vec2 e = min(q, 1.0 - q);
    a *= near * (whole ? 1.0 : smoothstep(0.0, 0.03, min(e.x, e.y))) * uKey.x * smoothstep(0.1, 0.4, uKey.w);
    fragColor = vec4(c * a, a);
}
