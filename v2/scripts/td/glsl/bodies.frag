// Step 6. Draws the stick figures: live bodies now, and red ghosts where they may be later.
// in 0: the numbers from pose_stereo.py (/bodies), one per row: 4 figures of 40 (live 0, ghost 0,
//       live 1, ghost 1) = x y visibility for 13 joints, then how sure we are (0 = not there).
// out: premultiplied colour, see-through where there is no figure. Seen from TL, not rotated.
uniform vec4 uLive;     // rgb, opacity
uniform vec4 uGhost;    // rgb, opacity
uniform vec4 uLine;     // x: thickness (fraction of the height), y: ghost glow, z: fade unsure ghosts, w: signal 0..1
uniform vec4 uAspect;   // x: width / height
out vec4 fragColor;

// nose 0, then left/right: shoulders 1 2, elbows 3 4, wrists 5 6, hips 7 8, knees 9 10, ankles 11 12
const int NB = 12;
const ivec2 BONES[NB] = ivec2[NB](ivec2(1, 2), ivec2(7, 8), ivec2(1, 7), ivec2(2, 8), ivec2(1, 3), ivec2(3, 5),
                                  ivec2(2, 4), ivec2(4, 6), ivec2(7, 9), ivec2(9, 11), ivec2(8, 10), ivec2(10, 12));

float num(int row)
{
    ivec2 s = textureSize(sTD2DInputs[0], 0);
    return row < s.y ? texelFetch(sTD2DInputs[0], ivec2(s.x - 1, row), 0).r : 0.0;
}

vec3 joint(int fig, int j)      // position with y up and x stretched to square units, visibility
{
    int r = fig * 40 + j * 3;
    return vec3(num(r) * uAspect.x, 1.0 - num(r + 1), num(r + 2));
}

float segment(vec2 p, vec2 a, vec2 b)
{
    vec2 d = b - a;
    return length(p - a - d * clamp(dot(p - a, d) / max(dot(d, d), 1e-8), 0.0, 1.0));
}

float figure(int fig, vec2 p, float px, float glow)
{
    float w = uLine.x * 0.5, a = 0.0;
    vec3 J[13];
    for (int j = 0; j < 13; j++) J[j] = joint(fig, j);
    vec2 neck = 0.5 * (J[1].xy + J[2].xy), hips = 0.5 * (J[7].xy + J[8].xy);
    float head = max(length(neck - hips) * 0.22, w * 2.0);
    for (int i = 0; i < NB + 2; i++) {
        float d, v;
        if (i < NB) {
            vec3 A = J[BONES[i].x], B = J[BONES[i].y];
            d = segment(p, A.xy, B.xy);
            v = min(A.z, B.z);
        } else if (i == NB) {                       // head: a ring around the nose
            d = abs(length(p - J[0].xy) - head);
            v = J[0].z;
        } else {                                    // neck: from the shoulders up to the ring
            vec2 n = J[0].xy - neck;
            float l = length(n);
            if (l <= head) continue;
            d = segment(p, neck, neck + n * (1.0 - head / l));
            v = min(J[0].z, min(J[1].z, J[2].z));
        }
        float s = 1.0 - smoothstep(w - px, w + px, d);
        s = max(s, glow * 0.6 * exp(-max(d - w, 0.0) / (w * 3.0)));
        a = max(a, s * smoothstep(0.15, 0.5, v));       // joints the camera cannot see fade out
    }
    return a;
}

void main()
{
    vec2 p = vec2(vUV.s * uAspect.x, vUV.t);
    float px = fwidth(p.y);
    vec4 c = vec4(0.0);
    for (int who = 0; who < 2; who++) {
        float sure = num(who * 80 + 79);
        if (sure > 0.0) {
            float a = figure(who * 2 + 1, p, px, uLine.y) * uGhost.a * mix(1.0, sure, uLine.z);
            c = vec4(uGhost.rgb, 1.0) * a + c * (1.0 - a);
        }
    }
    for (int who = 0; who < 2; who++)                   // live bodies on top
        if (num(who * 80 + 39) > 0.0) {
            float a = figure(who * 2, p, px, 0.0) * uLive.a;
            c = vec4(uLive.rgb, 1.0) * a + c * (1.0 - a);
        }
    fragColor = c * smoothstep(0.1, 0.4, uLine.w);      // gone when the tracker stops
}
