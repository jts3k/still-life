// Step 5a. Make the four views comparable. The cameras differ in exposure and tint, so match on
// local detail instead of raw colour: (luma - local mean) / local contrast.
// in 0: quad.  out: R detail, G local contrast (how much there is to match on), B luma.
out vec4 fragColor;

const vec3 LUMA = vec3(0.299, 0.587, 0.114);
const int R = 4;

void main()
{
    ivec2 size = textureSize(sTD2DInputs[0], 0);
    ivec2 tile = size / 2;
    ivec2 p = ivec2(vUV.st * vec2(size));
    ivec2 lo = (p / tile) * tile;            // stay inside this camera's tile
    ivec2 hi = lo + tile - 1;
    float s = 0.0, ss = 0.0, n = 0.0;
    for (int y = -R; y <= R; y++)
        for (int x = -R; x <= R; x++) {
            float l = dot(texelFetch(sTD2DInputs[0], clamp(p + ivec2(x, y), lo, hi), 0).rgb, LUMA);
            s += l; ss += l * l; n += 1.0;
        }
    float mean = s / n;
    float dev = sqrt(max(ss / n - mean * mean, 0.0));
    float l = dot(texelFetch(sTD2DInputs[0], p, 0).rgb, LUMA);
    fragColor = vec4((l - mean) / (dev + 0.012), dev, l, 1.0);
}
