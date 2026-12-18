// Step 5e. Turn 1/Z into things to use.
// in 0: 1/Z + confidence.
// out: R distance in metres, G confidence, B grey for looking at (white = near), A slice mask.
uniform vec4 uSlice;    // x: near (m), y: far (m), z: softness (m), w: ignore confidence below this
uniform vec4 uView;     // x: nearest, y: farthest distance (m) of the grey picture
out vec4 fragColor;

void main()
{
    vec2 s = texture(sTD2DInputs[0], vUV.st).rg;
    float z = 1.0 / max(s.r, 0.02);                      // 50 m stands for "far away"
    float soft = max(uSlice.z, 0.001);
    float m = smoothstep(uSlice.x - soft, uSlice.x, z) * (1.0 - smoothstep(uSlice.y, uSlice.y + soft, z));
    m *= uSlice.w > 0.0 ? smoothstep(uSlice.w * 0.5, uSlice.w, s.g) : 1.0;
    float grey = (1.0 / z - 1.0 / uView.y) / (1.0 / uView.x - 1.0 / uView.y);
    fragColor = vec4(z, s.g, clamp(grey, 0.0, 1.0), m);
}
