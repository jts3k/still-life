// Step 8. Four masks, one per camera, cut along the body: r = TL, g = TR, b = BL, a = BR. They add up to 1.
// in 0: the numbers (see bodies.frag).  Seen from TL, not rotated, like refocus's shift_XX.
//
// Each camera owns one limb, laid out like the cameras: the body's right arm TL, left arm TR, right leg BL,
// left leg BR (facing the camera, the body's right is on the picture's left; turning round swaps them).
// Nearest limb: every pixel goes to the limb it is closest to, so the seams run between the limbs.
// Wedges: every pixel goes to the limb it points at, seen from the hips, so the seams are rays.
// Nobody there: each camera keeps its own quarter of the frame.
uniform vec4 uPick;     // x: person (0, 1, -1 = auto), y: 1 = live, 0 = predicted, z: 0 = nearest limb, 1 = wedges, w: signal 0..1
uniform vec4 uMask;     // x: seam softness, y: width / height
out vec4 fragColor;

float num(int row)
{
    ivec2 s = textureSize(sTD2DInputs[0], 0);
    return row < s.y ? texelFetch(sTD2DInputs[0], ivec2(s.x - 1, row), 0).r : 0.0;
}

int pick()      // the same choice as ghost_guide.frag
{
    int who = int(uPick.x);
    if (who < 0) {
        who = fract(num(160)) > 0.25 ? 1 : 0;
        if (num(who * 80 + 39) <= 0.0) who = 1 - who;
    }
    return who * 2 + (uPick.y > 0.5 ? 0 : 1);
}

float segment(vec2 p, vec2 a, vec2 b)
{
    vec2 d = b - a;
    return length(p - a - d * clamp(dot(p - a, d) / max(dot(d, d), 1e-8), 0.0, 1.0));
}

// shoulder or hip, then elbow or knee, then wrist or ankle, in TL TR BL BR order
const ivec3 LIMB[4] = ivec3[4](ivec3(2, 4, 6), ivec3(1, 3, 5), ivec3(8, 10, 12), ivec3(7, 9, 11));

vec4 rest(vec2 uv)      // TD's uv has y up, so TL is the top left
{
    float s = max(uMask.x * 0.5, 0.002);
    float l = 1.0 - smoothstep(0.5 - s, 0.5 + s, uv.x), t = smoothstep(0.5 - s, 0.5 + s, uv.y);
    return vec4(l * t, (1.0 - l) * t, l * (1.0 - t), (1.0 - l) * (1.0 - t));
}

void main()
{
    vec4 still = rest(vUV.st);
    int fig = pick();
    float here = num(fig * 40 + 39) > 0.0 ? smoothstep(0.1, 0.4, uPick.w) : 0.0;
    if (here <= 0.0) { fragColor = still; return; }

    vec2 J[13];
    float V[13];
    for (int j = 0; j < 13; j++) {
        int r = fig * 40 + j * 3;
        J[j] = vec2(num(r) * uMask.y, 1.0 - num(r + 1));
        V[j] = smoothstep(0.15, 0.5, num(r + 2));
    }
    vec2 p = vec2(vUV.s * uMask.y, vUV.t);
    vec2 hips = 0.5 * (J[7] + J[8]), neck = 0.5 * (J[1] + J[2]);
    float torso = max(length(neck - hips), 0.03);

    float d[4];
    float temp;
    if (uPick.z < 0.5) {
        for (int i = 0; i < 4; i++) {
            ivec3 k = LIMB[i];
            float a = segment(p, J[k.x], J[k.y]), b = segment(p, J[k.y], J[k.z]);
            // a limb the camera cannot see only claims what nothing else is near
            d[i] = min(a + (1.0 - V[k.x] * V[k.y]) * 2.0, b + (1.0 - V[k.y] * V[k.z]) * 2.0) / torso;
        }
        temp = uMask.x;
    } else {
        float ang = atan(p.y - hips.y, p.x - hips.x);
        for (int i = 0; i < 4; i++) {
            ivec3 k = LIMB[i];
            vec2 tip = V[k.z] > 0.3 ? J[k.z] : J[k.y];      // the hand or foot, else the elbow or knee
            float a = abs(ang - atan(tip.y - hips.y, tip.x - hips.x));
            d[i] = min(a, 6.2831853 - a);
        }
        temp = uMask.x * 3.0;
    }
    // soft nearest: the closest limb gets 1 away from the seams, shared across them
    float m = min(min(d[0], d[1]), min(d[2], d[3]));
    vec4 w;
    for (int i = 0; i < 4; i++) w[i] = exp(-(d[i] - m) / max(temp, 1e-3));
    w /= w.x + w.y + w.z + w.w;
    fragColor = mix(still, w, here);
}
