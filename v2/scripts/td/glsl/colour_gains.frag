// Step 1b. How much to scale each camera's red, green and blue so that it matches TL.
// Compares the average of the middle of each view, and drifts there slowly so nothing pumps.
// in 0: rectified quad, in 1: this shader's last output.  out: 4x1 pixels, TL TR BL BR.
uniform vec4 uMix;      // x: how far to move this frame
out vec4 fragColor;

const int NX = 48, NY = 27;

vec3 average(int cam)
{
    vec2 origin = vec2(float(cam & 1), 1.0 - float(cam >> 1)) * 0.5;
    vec3 s = vec3(0.0);
    for (int y = 0; y < NY; y++)
        for (int x = 0; x < NX; x++) {
            vec2 uv = 0.25 + 0.5 * (vec2(x, y) + 0.5) / vec2(NX, NY);
            s += textureLod(sTD2DInputs[0], origin + uv * 0.5, 0.0).rgb;
        }
    return s / float(NX * NY);
}

void main()
{
    int cam = int(vUV.s * 4.0);
    vec3 want = cam == 0 ? vec3(1.0) : clamp((average(0) + 0.004) / (average(cam) + 0.004), 0.6, 1.6);
    vec4 old = texelFetch(sTD2DInputs[1], ivec2(cam, 0), 0);
    fragColor = vec4(old.a > 0.5 ? mix(old.rgb, want, uMix.x) : want, 1.0);
}
