// Step 8. Layers the four cameras through their masks.
// in 0: masks (r TL, g TR, b BL, a BR), in 1-4: TL TR BL BR, already lined up at the focus distance (refocus's shift_XX).
uniform vec4 uSeam;     // rgb: colour of the seam lines, a: their strength
out vec4 fragColor;

void main()
{
    vec4 w = texture(sTD2DInputs[0], vUV.st);
    vec4 c = w.r * texture(sTD2DInputs[1], vUV.st) + w.g * texture(sTD2DInputs[2], vUV.st)
           + w.b * texture(sTD2DInputs[3], vUV.st) + w.a * texture(sTD2DInputs[4], vUV.st);
    // a seam is where no camera has most of the pixel
    float edge = 1.0 - smoothstep(0.55, 0.9, max(max(w.r, w.g), max(w.b, w.a)));
    fragColor = vec4(mix(c.rgb, uSeam.rgb, edge * uSeam.a), 1.0);
}
