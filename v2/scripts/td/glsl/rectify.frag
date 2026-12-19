// Step 1a. Straighten the four camera views. The Pi sends the sensor mosaic untouched; this removes
// each lens's distortion and turns all four onto one common plane, where distance is a pure shift (rig.py).
// Same maths as OpenCV's initUndistortRectifyMap. Needs LensPosition 1.5, like the calibration.
// in 0: raw mosaic.  out: TL TR / BL BR, same size as the mosaic. Black where a camera does not see.
// For each camera (values from rig.rectify_uniforms, positions as fractions of one view, y down):
//   R0 R1 R2: output position -> ray in that camera, with lens k1 k2 k3 in w
//   K: fx fy cx cy      P: lens p1 p2, then column and row (from the top) in the mosaic
uniform vec4 uTL_R0, uTL_R1, uTL_R2, uTL_K, uTL_P;
uniform vec4 uTR_R0, uTR_R1, uTR_R2, uTR_K, uTR_P;
uniform vec4 uBL_R0, uBL_R1, uBL_R2, uBL_K, uBL_P;
uniform vec4 uBR_R0, uBR_R1, uBR_R2, uBR_K, uBR_P;
out vec4 fragColor;

vec4 view(vec2 uv, vec4 R0, vec4 R1, vec4 R2, vec4 K, vec4 P)
{
    vec3 o = vec3(uv, 1.0);
    vec3 ray = vec3(dot(R0.xyz, o), dot(R1.xyz, o), dot(R2.xyz, o));
    vec2 p = ray.xy / ray.z;
    float r2 = dot(p, p);
    float k = 1.0 + r2 * (R0.w + r2 * (R1.w + r2 * R2.w));
    vec2 q = p * k + vec2(2.0 * P.x * p.x * p.y + P.y * (r2 + 2.0 * p.x * p.x),
                          P.x * (r2 + 2.0 * p.y * p.y) + 2.0 * P.y * p.x * p.y);
    vec2 s = q * K.xy + K.zw;
    vec2 half_px = 1.0 / vec2(textureSize(sTD2DInputs[0], 0));      // half a pixel of one view
    if (any(lessThan(s, half_px)) || any(greaterThan(s, 1.0 - half_px))) return vec4(0.0, 0.0, 0.0, 1.0);
    vec2 m = (s + P.zw) * 0.5;
    return vec4(textureLod(sTD2DInputs[0], vec2(m.x, 1.0 - m.y), 0.0).rgb, 1.0);
}

void main()
{
    vec2 p = vec2(vUV.s, 1.0 - vUV.t) * 2.0;        // y down, 0..2 across the four views
    vec2 uv = fract(p);
    vec4 c;
    if (p.y < 1.0) c = p.x < 1.0 ? view(uv, uTL_R0, uTL_R1, uTL_R2, uTL_K, uTL_P)
                                 : view(uv, uTR_R0, uTR_R1, uTR_R2, uTR_K, uTR_P);
    else           c = p.x < 1.0 ? view(uv, uBL_R0, uBL_R1, uBL_R2, uBL_K, uBL_P)
                                 : view(uv, uBR_R0, uBR_R1, uBR_R2, uBR_K, uBR_P);
    fragColor = c;
}
