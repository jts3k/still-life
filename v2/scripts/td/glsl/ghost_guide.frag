// Step 7. The predicted body as a solid, shaded shape, in the whole picture or close up: what the
// image generator is asked to turn into something else.
// in 0: the numbers (see bodies.frag).  out: rgb = guide picture, a = body shape.
uniform vec4 uAspect;   // x: width / height of the picture, y: which person (0, 1, or -1 = auto), z: 0 = ghost, 1 = live, w: 1 = whole picture, 0 = close up
uniform vec4 uBody;     // x: limb thickness, y: strands 0..1, z: seconds (moves the strands), w: colour 0..1
out vec4 fragColor;

float num(int row)
{
    ivec2 s = textureSize(sTD2DInputs[0], 0);
    return row < s.y ? texelFetch(sTD2DInputs[0], ivec2(s.x - 1, row), 0).r : 0.0;
}

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

float noise(vec2 p)
{
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

// limbs: from, to, thickness at each end (in torso lengths)
const int NB = 13;
const ivec2 BONES[NB] = ivec2[NB](ivec2(1, 8), ivec2(2, 7), ivec2(1, 7), ivec2(2, 8), ivec2(1, 2), ivec2(1, 3), ivec2(3, 5),
                                  ivec2(2, 4), ivec2(4, 6), ivec2(7, 9), ivec2(9, 11), ivec2(8, 10), ivec2(10, 12));
const vec2 THICK[NB] = vec2[NB](vec2(.20, .20), vec2(.20, .20), vec2(.17, .20), vec2(.17, .20), vec2(.15, .15), vec2(.13, .10),
                                vec2(.10, .07), vec2(.13, .10), vec2(.10, .07), vec2(.19, .13), vec2(.13, .08), vec2(.19, .13),
                                vec2(.13, .08));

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
    if (num(fig * 40 + 39) <= 0.0) { fragColor = vec4(0.0); return; }
    vec2 J[13];
    float V[13];
    for (int j = 0; j < 13; j++) {
        int r = fig * 40 + j * 3;
        J[j] = vec2(num(r) * uAspect.x, 1.0 - num(r + 1));
        V[j] = smoothstep(0.15, 0.5, num(r + 2));
    }
    vec2 hips = 0.5 * (J[7] + J[8]), neck = 0.5 * (J[1] + J[2]);
    // the same square as in ghost_place.frag
    float torso = max(length(neck - hips), 0.03), reach = 0.0;
    for (int j = 0; j < 13; j++) if (V[j] > 0.5) reach = max(reach, length(J[j] - hips));
    float halfsize = max(2.3 * torso, 1.18 * reach);
    bool whole = uAspect.w > 0.5;
    vec2 p = whole ? vec2(vUV.s * uAspect.x, vUV.t) : hips + (vUV.st * 2.0 - 1.0) * halfsize;
    // how many strands fit: fewer when the body is small, or they turn to grey
    float torso_px = torso / fwidth(p.y);
    float fine = min(75.0, torso_px * 0.9);

    float height = 0.0, strands = 0.0;
    for (int i = 0; i < NB + 1; i++) {
        vec2 a, b, t; float v;
        if (i < NB) { a = J[BONES[i].x]; b = J[BONES[i].y]; t = THICK[i]; v = V[BONES[i].x] * V[BONES[i].y]; }
        else { a = J[0] - (J[0] - neck) * 0.75; b = J[0] + (J[0] - neck) * 0.12; t = vec2(.12, .25); v = V[0]; }
        vec2 d = b - a;
        float len = max(length(d), 1e-5), k = clamp(dot(p - a, d) / (len * len), 0.0, 1.0);
        float r = mix(t.x, t.y, k) * torso * uBody.x;
        vec2 off = p - a - d * k;
        float h = v * sqrt(max(1.0 - dot(off, off) / (r * r), 0.0)) * (0.75 + 0.25 * r / (0.2 * torso * uBody.x));
        if (h > height) {
            height = h;
            // thin wavy lines running along the limb
            vec2 q = vec2(dot(p - a, d), dot(p - a, vec2(-d.y, d.x))) / len / torso;
            float wob = noise(q * 5.0 + float(i) * 7.0 + uBody.z * 0.15) * 0.35 + noise(q * 14.0 + float(i)) * 0.08;
            strands = 0.5 + 0.5 * sin((q.y + wob) * fine);
        }
    }
    float shade = height * mix(1.0, 0.25 + 0.95 * strands, uBody.y);
    // patches of colour, moving with the body, so the generator has something to pick colours from
    vec2 cq = (p - hips) / torso * 4.0;
    vec3 col = vec3(noise(cq + 3.1), noise(cq + 17.7), noise(cq + 41.3));
    col = clamp((col - 0.5) * 2.2 + 0.6, 0.0, 1.3);
    fragColor = vec4(clamp(shade * mix(vec3(1.0), col, uBody.w), 0.0, 1.0), smoothstep(0.0, 0.25, height));
}
