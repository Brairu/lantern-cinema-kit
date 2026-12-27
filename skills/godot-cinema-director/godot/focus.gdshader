shader_type spatial;
render_mode unshaded, fog_disabled, depth_test_disabled, depth_draw_never;
// Rack focus for the Compatibility renderer, which has no camera blur.
// MeshInstance3D, child of the Camera3D: QuadMesh 2 x 2, flip_faces on, extra_cull_margin at its maximum.
// Animate focus_m (meters, along the camera axis). blur = largest radius as a fraction of the screen height.
// Known limit: the screen copy has no transparent objects; they vanish or stay sharp. Check it in a render.
uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;
uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
uniform float focus_m = 2.0;
uniform float sharp_m = 0.35;   // fully sharp band, in front and behind
uniform float gain = 1.0;       // 1 = at twice the focus distance the blur is half its maximum
uniform float blur : hint_range(0.0, 0.05) = 0.012;

void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}

float meters(vec2 uv, mat4 inverse_p) {
	float d = texture(depth_tex, uv).x;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec3 ndc = vec3(uv, d) * 2.0 - 1.0;
#else
	vec3 ndc = vec3(uv * 2.0 - 1.0, d);
#endif
	vec4 v = inverse_p * vec4(ndc, 1.0);
	return -v.z / v.w;
}

vec3 screen_color(vec3 c) {
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	// In this mode Godot passes every ALBEDO through an approximate color curve and undoes it with the exact one: dark tones drop.
	// The copied screen has been through that once. Without this correction, turning focus on darkened the blacks by up to 7 levels (measured in Godot 4.8).
	vec3 l = pow((c + 0.055) / 1.055, vec3(2.4));
	vec3 s = sqrt(l);
	for (int i = 0; i < 3; i++) {
		s -= (s * (s * (s * 0.305306011 + 0.682171111) + 0.012522878) - l) / (s * (s * 0.915918033 + 1.364342222) + 0.012522878);
	}
	return s;
#else
	return c;
#endif
}

float blur_at(float z) {
	float off = max(0.0, abs(z - focus_m) - sharp_m);
	return clamp(gain * off / max(z, 0.01), 0.0, 1.0);
}

void fragment() {
	float aspect = VIEWPORT_SIZE.x / VIEWPORT_SIZE.y;
	float here = blur_at(meters(SCREEN_UV, INV_PROJECTION_MATRIX));
	vec3 total_c = texture(screen, SCREEN_UV).rgb;
	float weight = 1.0;
	// 16 samples in a spiral; each one counts only if it is blurred itself, so sharp things don't bleed
	for (int i = 0; i < 16; i++) {
		float a = float(i) * 2.399963;
		float r = sqrt((float(i) + 0.5) / 16.0) * blur;
		vec2 uv = SCREEN_UV + vec2(cos(a) / aspect, sin(a)) * r * max(here, 0.0);
		float la = blur_at(meters(uv, INV_PROJECTION_MATRIX));
		float w = min(1.0, la / max(here, 0.001));
		total_c += texture(screen, uv).rgb * w;
		weight += w;
	}
	ALBEDO = screen_color(total_c / weight);
}
