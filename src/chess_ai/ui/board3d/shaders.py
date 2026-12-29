"""GLSL programs of the 3D board."""

from __future__ import annotations

SCENE_VERTEX: str = """
#version 330
uniform mat4 camera;
uniform mat4 light;
in vec3 in_position;
in vec3 in_normal;
in vec3 offset;
in vec3 scale;
in float turn;
in vec3 bottom_color;
in vec3 top_color;
in float glow;
out vec3 position;
out vec3 normal;
out vec3 color;
out vec4 shadow_position;
out float emission;

void main() {
    float c = cos(turn), s = sin(turn);
    mat3 rotation = mat3(c, 0, -s, 0, 1, 0, s, 0, c);
    position = rotation * (in_position * scale) + offset;
    normal = rotation * (in_normal / scale);
    color = mix(bottom_color, top_color, clamp(in_position.y, 0.0, 1.0));
    emission = glow;
    shadow_position = light * vec4(position, 1.0);
    gl_Position = camera * vec4(position, 1.0);
}
"""

SCENE_FRAGMENT: str = """
#version 330
uniform vec3 eye;
uniform vec3 sun;
uniform sampler2DShadow shadow_map;
in vec3 position;
in vec3 normal;
in vec3 color;
in vec4 shadow_position;
in float emission;
out vec4 result;

float sunlight(float facing) {
    vec3 p = shadow_position.xyz * 0.5 + 0.5;
    p.z -= mix(0.004, 0.0012, facing);
    vec2 texel = 1.0 / vec2(textureSize(shadow_map, 0));
    float sum = 0.0;
    for (int x = -2; x <= 2; x++)
        for (int y = -2; y <= 2; y++)
            sum += texture(shadow_map, vec3(p.xy + vec2(x, y) * texel * 1.3, p.z));
    return sum / 25.0;
}

void main() {
    vec3 n = normalize(normal);
    vec3 view = normalize(eye - position);
    if (dot(n, view) < 0.0) n = -n;
    float facing = max(dot(n, sun), 0.0);
    float direct = facing > 0.0 ? facing * sunlight(facing) : 0.0;
    float sky = 0.5 + 0.5 * n.y;
    vec3 ambient = mix(vec3(0.24, 0.17, 0.28), vec3(0.42, 0.38, 0.46), sky);
    float shine = pow(max(dot(n, normalize(sun + view)), 0.0), 42.0) * direct;
    float rim = pow(1.0 - max(dot(n, view), 0.0), 3.0);
    vec3 lit = color * (ambient + vec3(0.88, 0.82, 0.74) * direct);
    lit += vec3(1.0, 0.93, 0.8) * shine * 0.28 + color * rim * 0.22;
    result = vec4(mix(lit, color, emission), 1.0);
}
"""

SHADOW_VERTEX: str = """
#version 330
uniform mat4 light;
in vec3 in_position;
in vec3 offset;
in vec3 scale;
in float turn;

void main() {
    float c = cos(turn), s = sin(turn);
    mat3 rotation = mat3(c, 0, -s, 0, 1, 0, s, 0, c);
    gl_Position = light * vec4(rotation * (in_position * scale) + offset, 1.0);
}
"""

SHADOW_FRAGMENT: str = """
#version 330
void main() {}
"""

BACKGROUND_VERTEX: str = """
#version 330
in vec2 in_corner;
out vec2 corner;
void main() {
    corner = in_corner;
    gl_Position = vec4(in_corner, 0.99999, 1.0);
}
"""

BACKGROUND_FRAGMENT: str = """
#version 330
uniform vec3 background;
uniform vec3 halo;
uniform float aspect;
in vec2 corner;
out vec4 result;
void main() {
    float distance = length(corner * vec2(aspect, 1.0));
    float share = pow(clamp(1.0 - distance / 1.25, 0.0, 1.0), 1.5);
    // A little noise hides the bands of a dark gradient.
    float noise = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5);
    result = vec4(background + halo * share + (noise - 0.5) / 255.0, 1.0);
}
"""
