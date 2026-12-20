// Step 9. Four camouflage masks, one per camera: r = TL, g = TR, b = BL, a = BR. They add up to 1.
// Four noise fields, one per camera; every pixel goes to whichever is highest, so the cameras show as blobs.
// The knobs come from the pose (scripts/td/camo.py). Seen from TL, not rotated, like refocus's shift_XX.
uniform vec4 uShape;    // x: blob size (picture heights), y: stretch 0..1, z: angle (deg), w: warp 0..1
uniform vec4 uLife;     // x: phase (flow added up), y: detail 0..1, z: edge softness 0..1, w: ride with the body 0..1
uniform vec4 uShare;    // TL TR BL BR, 0..1 (0.5 = even)
uniform vec4 uBody;     // xy: hips (picture heights, y up), z: width / height
out vec4 fragColor;

float hash(vec3 p)
{
    p = fract(p * vec3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.x + p.y) * p.z);
}

float noise(vec3 p)                     // smooth value noise, -1..1
{
    vec3 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n = mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
                  mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
    return n * 2.0 - 1.0;
}

float fbm(vec2 q, float t, float detail)    // 1 to 5 octaves, the last one faded in
{
    float oct = 1.0 + detail * 4.0, sum = 0.0, amp = 1.0, norm = 0.0;
    for (int o = 0; o < 5; o++) {
        float k = clamp(oct - float(o), 0.0, 1.0);
        if (k <= 0.0) break;
        sum += k * amp * noise(vec3(q, t + float(o) * 3.7));
        norm += k * amp;
        q = mat2(1.6, 1.2, -1.2, 1.6) * q;
        amp *= 0.5;
    }
    return sum / norm;
}

void main()
{
    vec2 p = vec2(vUV.s * uBody.z, vUV.t) - uBody.xy * uLife.w;
    float a = radians(uShape.z), c = cos(a), s = sin(a);
    vec2 q = mat2(c, -s, s, c) * p;                         // blobs lie along the angle
    q.x /= 1.0 + 3.0 * uShape.y;
    q /= max(uShape.x, 0.01);
    float t = uLife.x;
    q += uShape.w * 1.5 * vec2(fbm(q * 0.5 + 11.0, t * 0.5, 0.3), fbm(q * 0.5 - 7.0, t * 0.5, 0.3));

    vec4 n;
    for (int i = 0; i < 4; i++)
        n[i] = fbm(q + vec2(float(i) * 17.3, float(i) * -9.1), t + float(i) * 5.1, uLife.y) + (uShare[i] - 0.5) * 0.8;
    // soft "highest wins": sharp at 0, blended at 1
    float temp = mix(0.004, 0.2, uLife.z * uLife.z);
    float m = max(max(n.x, n.y), max(n.z, n.w));
    vec4 w = exp((n - m) / temp);
    fragColor = w / (w.x + w.y + w.z + w.w);
}
