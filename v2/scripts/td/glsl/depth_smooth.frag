// Step 5d. Calm flicker over time. Small changes are eased in; a confident jump (someone
// walked in) goes through at once.
// in 0: newest 1/Z + confidence, in 1: previous result (feedback).
uniform vec4 uMix;      // x: how much of the newest frame to take, 0..1
out vec4 fragColor;

void main()
{
    vec2 a = texture(sTD2DInputs[0], vUV.st).rg;
    vec4 b = texture(sTD2DInputs[1], vUV.st);
    float jump = smoothstep(0.05, 0.15, abs(a.r - b.r)) * smoothstep(0.1, 0.4, a.g);
    float k = b.a < 0.5 ? 1.0 : max(uMix.x, jump);      // no previous frame yet: take the new one
    fragColor = vec4(mix(b.rg, a, k), 0.0, 1.0);
}
