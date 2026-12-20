// Step 10. Sculpture: the body's joints joined the wrong way (a foot to a shoulder, a wrist to a knee), as
// beams of brushed steel, chrome, clear plexiglass or tinted acrylic, drawn over the picture.
// in 0: the numbers (see bodies.frag), smoothed.  in 1: the picture behind, seen from TL, not rotated.
// in 2: the numbers unsmoothed (the last one says whom the tracker follows; smoothing would scramble it).
// Ray-marched in 3D: x, y = the picture (heights), z = towards the viewer. MediaPipe's 2D joints get a made-up
// depth from the seed, so beams cross in front of and behind each other.
uniform vec4 uPick;     // x: person (0, 1, -1 = auto), y: 1 = live, 0 = predicted, z: 1 = join both dancers, w: signal 0..1
uniform vec4 uBeams;    // x: how many, y: seed, z: thickness, w: overshoot (both in torso lengths)
uniform vec4 uForm;     // x: profile 0 round, 1 square, 2 plate, y: weld, z: depth, w: node size (torso lengths)
uniform vec4 uLook;     // x: 0 brushed steel, 1 chrome, 2 clear plexiglass, 3 tinted acrylic, y: room in reflections, z: refraction, w: picture brightness
uniform vec4 uTint;     // rgb: tint, a: turn about the hips (radians)
uniform vec4 uAspect;   // x: width / height, y: fade unsure predictions 0..1 (0 = always solid)
out vec4 fragColor;

const int MAXJ = 26;
const int MAXB = 32;
const int NBONES = 12;
const ivec2 BONES[NBONES] = ivec2[NBONES](ivec2(1, 2), ivec2(7, 8), ivec2(1, 7), ivec2(2, 8), ivec2(1, 3), ivec2(3, 5),
                                          ivec2(2, 4), ivec2(4, 6), ivec2(7, 9), ivec2(9, 11), ivec2(8, 10), ivec2(10, 12));
vec3 P[MAXJ];
float PV[MAXJ];
bool USED[MAXJ];
ivec2 BEAM[MAXB];
int NJ = 0, NB = 0;
float RAD, OVER, WELD, NODE;
int PROFILE;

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

bool bone(int a, int b)
{
    if (a >= 13 != b >= 13) return false;               // two dancers: never a real bone
    a = a % 13; b = b % 13;
    for (int i = 0; i < NBONES; i++)
        if ((BONES[i].x == a && BONES[i].y == b) || (BONES[i].x == b && BONES[i].y == a)) return true;
    return false;
}

float smin(float a, float b, float k)
{
    if (k <= 0.0) return min(a, b);
    float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
    return mix(b, a, h) - k * h * (1.0 - h);
}

// one beam from a to b: distance, and where along it (for the brushing)
float beam(vec3 p, vec3 a, vec3 b, float r, out vec3 axis)
{
    vec3 d = b - a;
    float L = max(length(d), 1e-5);
    vec3 t = d / L;
    axis = t;
    a -= t * OVER;
    L += 2.0 * OVER;
    float h = dot(p - a, t);
    if (PROFILE == 0) return length(p - a - t * clamp(h, 0.0, L)) - r;
    vec3 u = normalize(cross(t, abs(t.z) > 0.95 ? vec3(1, 0, 0) : vec3(0, 0, 1)));   // across, in the picture
    vec3 w = cross(t, u);                                                            // across, towards the viewer
    vec2 e = PROFILE == 1 ? vec2(r) : vec2(r * 2.4, r * 0.22);
    float round_ = min(e.x, e.y) * 0.3;
    vec3 q = abs(vec3(h - 0.5 * L, dot(p - a, u), dot(p - a, w))) - vec3(0.5 * L, e) + round_;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0) - round_;
}

float scene(vec3 p, out vec3 axis)
{
    float d = 1e9, best = 1e9;
    axis = vec3(1, 0, 0);
    for (int i = 0; i < MAXB; i++) {
        if (i >= NB) break;
        int a = BEAM[i].x, b = BEAM[i].y;
        float r = RAD * min(PV[a], PV[b]);
        if (r < 1e-4) continue;
        vec3 ax;
        float di = beam(p, P[a], P[b], r, ax);
        if (di < best) { best = di; axis = ax; }
        d = smin(d, di, WELD);
    }
    if (NODE > 0.0)
        for (int j = 0; j < MAXJ; j++) {
            if (j >= NJ) break;
            if (!USED[j] || PV[j] < 0.05) continue;
            float s = NODE * PV[j];
            float dn = PROFILE == 0 ? length(p - P[j]) - s
                                    : length(max(abs(p - P[j]) - s * 0.8, 0.0)) - s * 0.2;
            d = smin(d, dn, WELD);
        }
    return d;
}

float scene(vec3 p) { vec3 a; return scene(p, a); }

vec3 normal_at(vec3 p)
{
    const vec2 e = vec2(0.0007, 0.0);
    return normalize(vec3(scene(p + e.xyy) - scene(p - e.xyy), scene(p + e.yxy) - scene(p - e.yxy),
                          scene(p + e.yyx) - scene(p - e.yyx)));
}

vec3 picture(vec2 uv) { return texture(sTD2DInputs[1], clamp(uv, 0.001, 0.999)).rgb * uLook.w; }

// a photo studio with long softboxes, partly replaced by the room the camera sees
vec3 env(vec3 r, vec2 uv)
{
    vec3 c = mix(vec3(0.03), vec3(0.22), smoothstep(-0.4, 0.9, r.y));
    c += 0.9 * smoothstep(0.4, 0.95, r.z) * smoothstep(0.7, 0.35, abs(r.x - 0.2)) * smoothstep(0.8, 0.4, abs(r.y - 0.15));
    c += 2.5 * smoothstep(0.07, 0.0, abs(r.y - 0.55)) * smoothstep(0.8, 0.5, abs(r.x + 0.1));
    c += 1.4 * smoothstep(0.05, 0.0, abs(r.x + 0.65)) * smoothstep(0.7, 0.3, abs(r.y - 0.1));
    c += 0.8 * smoothstep(0.04, 0.0, abs(r.x - 0.7)) * smoothstep(0.5, 0.2, abs(r.y + 0.1));
    return mix(c, picture(uv + r.xy * 0.2) * 1.3 + c * 0.25, uLook.y);
}

void load(int fig, int base, float torso, vec3 hips)
{
    float depth = uForm.z * torso, turn = uTint.a, c = cos(turn), s = sin(turn);
    for (int j = 0; j < 13; j++) {
        int r = fig * 40 + j * 3;
        vec3 p = vec3(num(r) * uAspect.x, 1.0 - num(r + 1), (hash(vec2(uBeams.y * 1.37, float(base + j))) - 0.5) * depth);
        vec3 o = p - vec3(hips.xy, 0.0);
        P[base + j] = vec3(hips.x + o.x * c - o.z * s, p.y, o.x * s + o.z * c);
        PV[base + j] = smoothstep(0.15, 0.5, num(r + 2));
        USED[base + j] = false;
    }
}

void main()
{
    vec2 uv = vUV.st;
    vec3 back = picture(uv);
    // whose joints
    int who = int(uPick.x);
    if (who < 0) {
        ivec2 s2 = textureSize(sTD2DInputs[2], 0);
        who = fract(texelFetch(sTD2DInputs[2], ivec2(s2.x - 1, min(160, s2.y - 1)), 0).r) > 0.25 ? 1 : 0;
        if (num(who * 80 + 39) <= 0.01) who = 1 - who;
    }
    int lv = uPick.y > 0.5 ? 0 : 1;
    int f0 = who * 2 + lv, f1 = (1 - who) * 2 + lv;
    // how sure: 1 for the live body; for the predicted one, how alike the remembered moment was (sl2/predict.py)
    ivec2 s3 = textureSize(sTD2DInputs[2], 0);
    bool there = texelFetch(sTD2DInputs[2], ivec2(s3.x - 1, min(f0 * 40 + 39, s3.y - 1)), 0).r > 0.0;
    float sure = clamp(num(f0 * 40 + 39), 0.0, 1.0);
    float fade = (there ? mix(1.0, sure, uAspect.y) : sure) * smoothstep(0.1, 0.4, uPick.w);
    if (fade <= 0.001) { fragColor = vec4(back, 1.0); return; }

    vec2 sh = vec2(num(f0 * 40 + 21), num(f0 * 40 + 22)) + vec2(num(f0 * 40 + 24), num(f0 * 40 + 25));
    vec2 nk = vec2(num(f0 * 40 + 3), num(f0 * 40 + 4)) + vec2(num(f0 * 40 + 6), num(f0 * 40 + 7));
    vec3 hips = vec3(0.5 * sh.x * uAspect.x, 1.0 - 0.5 * sh.y, 0.0);
    float torso = max(length((sh - nk) * 0.5 * vec2(uAspect.x, 1.0)), 0.03);
    load(f0, 0, torso, hips);
    NJ = 13;
    if (uPick.z > 0.5 && num(f1 * 40 + 39) > 0.5) { load(f1, 13, torso, hips); NJ = 26; }
    RAD = uBeams.z * torso;
    OVER = uBeams.w * torso;
    WELD = uForm.y * torso;
    NODE = uForm.w * torso;
    PROFILE = int(uForm.x + 0.5);

    // which joints are joined: chosen by the seed alone, so beams do not jump when a joint flickers
    for (int i = 0; i < MAXB; i++) {
        if (float(i) >= uBeams.x) break;
        for (int k = 0; k < 16; k++) {
            vec2 h = vec2(hash(vec2(uBeams.y, float(i * 16 + k))), hash(vec2(uBeams.y + 71.3, float(i * 16 + k))));
            int a = min(int(h.x * float(NJ)), NJ - 1), b = min(int(h.y * float(NJ)), NJ - 1);
            if (a == b || bone(a, b)) continue;
            BEAM[NB++] = ivec2(a, b);
            USED[a] = USED[b] = true;
            break;
        }
    }

    // nothing near this pixel: skip the marching
    vec2 p2 = vec2(uv.x * uAspect.x, uv.y);
    float px = fwidth(p2.y), reach = RAD * (PROFILE == 2 ? 3.0 : 1.6) + WELD + px * 2.0, near2 = 1e9;
    for (int i = 0; i < MAXB; i++) {
        if (i >= NB) break;
        vec2 a = P[BEAM[i].x].xy, b = P[BEAM[i].y].xy, d = b - a;
        float L = max(length(d), 1e-5);
        a -= d / L * OVER; d += 2.0 * d / L * OVER;
        near2 = min(near2, length(p2 - a - d * clamp(dot(p2 - a, d) / dot(d, d), 0.0, 1.0)));
    }
    for (int j = 0; j < MAXJ; j++) if (j < NJ && USED[j]) near2 = min(near2, length(p2 - P[j].xy) - NODE * 1.2);
    if (near2 > reach) { fragColor = vec4(back, 1.0); return; }

    // march from the viewer into the picture
    vec3 ro = vec3(p2, 3.0), rd = vec3(0, 0, -1);
    float t = 0.0, dmin = 1e9;
    bool hit = false;
    for (int i = 0; i < 120; i++) {
        float d = scene(ro + rd * t);
        dmin = min(dmin, d);
        if (d < 0.0003) { hit = true; break; }
        t += d * 0.9;
        if (t > 6.0) break;
    }
    float cover = hit ? 1.0 : 1.0 - smoothstep(0.0, px * 1.5, dmin);
    if (cover <= 0.0) { fragColor = vec4(back, 1.0); return; }

    vec3 pos = ro + rd * t, axis;
    scene(pos, axis);
    vec3 n = normal_at(pos), V = -rd, R = reflect(rd, n);
    vec3 L1 = normalize(vec3(-0.5, 0.75, 0.55)), L2 = normalize(vec3(0.8, 0.1, -0.3));
    float ao = 0.0;
    for (int i = 1; i <= 4; i++) {
        float h = RAD * 0.6 * float(i);
        ao += (h - scene(pos + n * h)) / h;
    }
    ao = clamp(1.0 - ao * 0.2, 0.0, 1.0);
    float fres = 0.04 + 0.96 * pow(1.0 - max(dot(n, V), 0.0), 5.0);
    vec3 H = normalize(L1 + V);
    int mat = int(uLook.x + 0.5);
    vec3 col;
    if (mat == 0) {                                             // brushed steel: streaks along the beam
        vec3 across = normalize(cross(axis, n) + 1e-5);
        float streak = noise(vec2(dot(pos, across) * 900.0, dot(pos, axis) * 6.0));
        float TH = dot(axis, H);
        float aniso = pow(sqrt(max(1.0 - TH * TH, 0.0)), 90.0) * (0.5 + 0.7 * streak);
        vec3 base = mix(vec3(0.62, 0.64, 0.67), uTint.rgb, 0.08);
        col = base * (0.2 + 0.5 * max(dot(n, L1), 0.0)) * ao + base * aniso * 1.4
            + env(R, uv) * mix(0.25, 0.8, fres) * base * (0.8 + 0.3 * streak) + 0.3 * pow(max(dot(n, L2), 0.0), 8.0);
    } else if (mat == 1) {                                      // chrome: a mirror
        col = env(R, uv) * mix(vec3(0.9), uTint.rgb, 0.1) * mix(0.6, 1.0, ao)
            + 4.0 * pow(max(dot(n, H), 0.0), 300.0);
    } else {                                                    // plexiglass and acrylic: bends what is behind
        float thick = 1.0 / max(n.z, 0.25);
        vec3 seen = picture(uv + n.xy * uLook.z * 0.08);
        vec3 tint = mat == 2 ? mix(vec3(0.97, 0.99, 1.0), uTint.rgb, 0.15) : uTint.rgb;
        vec3 through = seen * pow(tint, vec3(mat == 2 ? 0.5 * thick : thick)) * (mat == 2 ? 0.93 : 0.85);
        float edge = pow(1.0 - abs(n.z), 2.5);                  // light caught in the edges
        col = through + env(R, uv) * (fres + 0.1) + mix(vec3(1.0), tint, 0.5) * edge * (mat == 2 ? 0.7 : 0.6)
            + 2.5 * pow(max(dot(n, H), 0.0), 250.0);
        col *= mix(0.85, 1.0, ao);
    }
    fragColor = vec4(mix(back, col, cover * fade), 1.0);
}
