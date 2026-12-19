// Step 1c. Apply colour_gains to the four views.
// in 0: rectified quad, in 1: colour_gains.
uniform vec4 uOn;       // x: 1 = match, 0 = leave the colours alone
out vec4 fragColor;

void main()
{
    int cam = (vUV.s < 0.5 ? 0 : 1) + (vUV.t < 0.5 ? 2 : 0);
    vec3 gain = mix(vec3(1.0), texelFetch(sTD2DInputs[1], ivec2(cam, 0), 0).rgb, uOn.x);
    fragColor = vec4(texture(sTD2DInputs[0], vUV.st).rgb * gain, 1.0);
}
