shader_type canvas_item;
// Equidistant fisheye. Full screen ColorRect, in a CanvasLayer above the scene.
// Works in the Compatibility renderer (it only reads the screen). The corners stay put; the center grows.
// diag: half diagonal of the fov in radians = atan(tan(fov/2) * length(vec2(1, aspect))). See half_diagonal().
uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_nearest;
uniform float diag : hint_range(0.1, 1.45) = 0.94;
uniform float strength : hint_range(0.0, 1.0) = 1.0;
uniform float aspect = 0.5625;

void fragment() {
	vec2 p = (SCREEN_UV - 0.5) * 2.0 * vec2(aspect, 1.0);
	float corner = length(vec2(aspect, 1.0));
	float r = length(p) / corner;
	float source_r = tan(r * diag) / tan(diag);
	float k = r > 0.0001 ? mix(1.0, source_r / r, strength) : mix(1.0, diag / tan(diag), strength);
	COLOR = vec4(texture(screen, 0.5 + (SCREEN_UV - 0.5) * k).rgb, 1.0);
}
