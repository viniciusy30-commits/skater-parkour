//@ fundo.v
#version 300 es
uniform mat4 inv;
uniform vec3 cam;
out vec3 dir;
void main(){
    vec2 p = vec2(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0);
    vec4 f = inv * vec4(p, 1.0, 1.0);
    dir = f.xyz / f.w - cam;
    gl_Position = vec4(p, 0.0, 1.0);
}
//@ fundo.f
#version 300 es
precision highp float;
precision mediump sampler2D;
precision mediump samplerCube;
uniform samplerCube ceu;
uniform sampler2D ruido;
uniform float t;
in vec3 dir;
out vec4 o;
float n(vec2 p){
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return textureLod(ruido, (i + f + 0.5) / 256.0, 0.0).r;
}
void main(){
    vec3 d = normalize(dir);
    vec3 c = texture(ceu, d).rgb;
    // aurora boreal: três cortinas onduladas, com a barra de baixo nítida e raios subindo
    if (d.y > -0.34 && d.y < 0.80) {
        vec2 q = d.xz / max(length(d.xz), 0.001);
        vec3 a = vec3(0.0);
        for (int k = 0; k < 3; k++) {
            float fk = float(k);
            float presente = smoothstep(0.40, 0.68, n(q * 1.7 + vec2(fk * 31.0 + t * 0.012, fk * 17.0 - t * 0.008)));
            if (presente <= 0.0) continue;
            float onda = n(q * 3.2 + vec2(t * 0.035 + fk * 9.0, fk * 5.0));
            float dobra = n(q * 8.0 + vec2(-t * 0.07, fk * 13.0));
            float base = -0.12 + fk * 0.15 + (onda - 0.5) * 0.26 + (dobra - 0.5) * 0.10;
            float h = d.y - base;
            if (h < -0.06 || h > 0.55) continue;
            vec2 qq = q + (dobra - 0.5) * 0.10 * vec2(-q.y, q.x) + h * 0.03 * vec2(-q.y, q.x);
            float r1 = n(qq * 48.0 + vec2(t * 0.22, fk * 40.0));
            float r2 = n(qq * 130.0 + vec2(-t * 0.45, fk * 70.0));
            float raios = 0.24 + 1.4 * r1 * r1 + 0.75 * r2 * r2 * r2;
            float alto = 0.06 + 0.17 * n(qq * 17.0 + vec2(t * 0.09, fk * 23.0));
            float forma = smoothstep(-0.055, 0.035, h) * exp(-max(h, 0.0) / alto) * (1.0 - smoothstep(0.35, 0.55, h));
            vec3 cor = mix(vec3(0.08, 1.0, 0.48), vec3(0.05, 0.62, 0.85), smoothstep(0.02, 0.11, h));
            cor = mix(cor, vec3(0.56, 0.16, 0.92), smoothstep(0.09, 0.27, h));
            cor += vec3(0.95, 0.22, 0.55) * exp(-h * h / 0.0004) * 0.40;
            a += cor * forma * raios * presente * (0.40 - fk * 0.08);
        }
        c += (1.0 - exp(-a)) * (1.0 - c * 0.6);
    }
    o = vec4(c, 1.0);
}
//@ quadro.v
#version 300 es
uniform mat4 vp;
uniform vec3 cam, centro, lado, cima;
out vec2 uv;
void main(){
    vec2 p = vec2((gl_VertexID & 1) == 1 ? 1.0 : -1.0, gl_VertexID > 1 ? 1.0 : -1.0);
    uv = p;
    gl_Position = vp * vec4(cam + (centro + lado * p.x + cima * p.y) * 60.0, 1.0);
}
//@ objeto.f
#version 300 es
precision mediump float;
precision mediump sampler2D;
precision mediump samplerCube;
uniform sampler2D tx;
uniform float brilho;
in vec2 uv;
out vec4 o;
void main(){ o = vec4(texture(tx, vec2(0.5 + 0.5 * uv.x, 0.5 - 0.5 * uv.y)).rgb * brilho, 1.0); }
//@ planeta.f
#version 300 es
precision highp float;
precision mediump sampler2D;
precision mediump samplerCube;
uniform sampler2D tx, anel, ruido;
uniform mat3 eixo;
uniform vec3 luz, atm, tinta;
uniform float giro, folga, nivel, px;
uniform int tipo;
in vec2 uv;
out vec4 o;
void main(){
    vec2 p = uv * folga;
    float r = length(p);
    vec3 cor = vec3(0.0);
    float a = 0.0, zp = -100.0;
    vec3 ax = vec3(0.0, 1.0, 0.0) * eixo;
    if (r < 1.0) {
        zp = sqrt(1.0 - r * r);
        vec3 n = vec3(p, zp);
        vec3 b = eixo * n;
        float lon = atan(b.z, b.x) + giro;
        vec2 tc = vec2(fract(-lon / 6.2831853), 0.5 - asin(clamp(b.y, -1.0, 1.0)) / 3.1415927);
        vec3 t = textureLod(tx, tc, nivel).rgb * tinta;
        float mu = dot(n, luz);
        float dia = smoothstep(-0.10, 0.22, mu);
        float l = max(mu, 0.0);
        float sombraAnel = 1.0;
        if (tipo == 2) {
            float s = -dot(n, ax) / dot(luz, ax);
            if (s > 0.0) {
                float dd = length(n + luz * s);
                if (dd > 1.24 && dd < 2.30) sombraAnel = 1.0 - 0.8 * textureLod(anel, vec2((dd - 1.24) / 1.06, 0.5), 0.0).a;
            }
        }
        cor = t * (0.035 + 1.22 * pow(l, 0.75) * sombraAnel) * (0.70 + 0.30 * zp);
        float borda = pow(1.0 - zp, 2.2);
        cor += atm * borda * (0.10 + 1.15 * dia);
        if (tipo == 1) {
            float terra = step(t.b, t.g + 0.02) * step(t.r, 0.85);
            vec2 g = tc * vec2(256.0, 128.0);
            float cidade = smoothstep(0.62, 0.86, textureLod(ruido, g / 64.0, 0.0).r) * step(0.72, textureLod(ruido, tc * vec2(3.0, 1.5), 0.0).r);
            cor += vec3(1.0, 0.72, 0.32) * cidade * terra * (1.0 - dia) * 0.9;
            vec3 h = normalize(luz + vec3(0.0, 0.0, 1.0));
            cor += vec3(0.75, 0.85, 1.0) * pow(max(dot(n, h), 0.0), 60.0) * step(t.g + 0.08, t.b) * dia * 0.6;
            cor += vec3(1.0, 0.45, 0.2) * borda * exp(-mu * mu / 0.03) * 0.8;
        }
        a = clamp((1.0 - r) / px + 0.3, 0.0, 1.0);
        cor *= a;
    }
    if (r > 0.985) {                                   // halo da atmosfera
        float lado = 0.5 + 0.5 * dot(p / r, luz.xy);
        float fora = max(r - 1.0, 0.0);
        cor += atm * (exp(-fora / 0.045) * 0.75 + exp(-fora / 0.20) * 0.22) * (0.12 + 1.0 * lado * lado) * (1.0 - a)
             * (1.0 - smoothstep(folga * 0.8, folga, r));
    }
    if (tipo == 2 && abs(ax.z) > 0.01) {
        float z = -dot(p, ax.xy) / ax.z;
        vec3 q = vec3(p, z);
        float dd = length(q);
        if (dd > 1.24 && dd < 2.30 && (r >= 1.0 || z > zp)) {
            vec4 k = textureLod(anel, vec2((dd - 1.24) / 1.06, 0.5), 0.0);
            float b = dot(q, luz);
            float sombra = (b < 0.0 && dot(q, q) - b * b < 1.0) ? 0.13 : 1.0;
            vec3 rc = k.rgb * (0.45 + 0.75 * abs(dot(ax, luz))) * sombra;
            cor = rc + cor * (1.0 - k.a);          // o PNG chega com a cor já multiplicada pelo alfa
            a = k.a + a * (1.0 - k.a);
        }
    }
    o = vec4(cor, a);
}
//@ rocha.f
#version 300 es
precision highp float;
precision mediump sampler2D;
precision mediump samplerCube;
uniform sampler2D tx, ruido;
uniform float giro, semente;
in vec2 uv;
out vec4 o;
float n(vec2 p){
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return textureLod(ruido, (i + f + 0.5) / 256.0, 0.0).r;
}
void main(){
    float ca = cos(giro), sa = sin(giro);
    vec2 p = mat2(ca, sa, -sa, ca) * uv * 1.25;
    vec2 u = p / max(length(p), 0.001);
    float raio = 0.82 + (n(u * 2.1 + semente) - 0.5) * 0.55 + (n(u * 6.0 + semente * 3.0) - 0.5) * 0.16;
    vec2 q = p / raio;
    q.x *= 0.92;
    float r = length(q);
    if (r >= 1.0) discard;
    float z = sqrt(1.0 - r * r);
    vec2 g = q * 4.0 + semente * 7.0;
    vec3 nn = normalize(vec3(q + vec2(n(g) - n(g + vec2(0.6, 0.0)), n(g) - n(g + vec2(0.0, 0.6))) * 1.3, z + 0.15));
    vec3 l = normalize(vec3(mat2(ca, sa, -sa, ca) * vec2(-0.7, 0.45), 0.55));
    vec3 t = textureLod(tx, vec2(q.x * 0.16 + semente * 0.13, q.y * 0.3 + 0.5), 1.0).rgb;
    float a = smoothstep(1.0, 0.93, r);
    o = vec4(t * (0.04 + 1.05 * max(dot(nn, l), 0.0)) * a, a);
}
//@ cauda.f
#version 300 es
precision highp float;
precision mediump sampler2D;
precision mediump samplerCube;
uniform sampler2D ruido;
uniform float t, forca, meteoro;
in vec2 uv;
out vec4 o;
float n(vec2 p){
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return textureLod(ruido, (i + f + 0.5) / 256.0, 0.0).r;
}
void main(){
    // uv.x = +1 na cabeça, -1 na ponta da cauda
    float x = (1.0 - uv.x) * 0.5 - 0.06;
    float y = uv.y;
    vec3 c = vec3(0.0);
    if (meteoro > 0.5) {
        float m = clamp(x / 0.94, 0.0, 1.0);
        c = mix(vec3(1.0, 0.97, 0.9), vec3(0.35, 0.6, 1.0), m) * exp(-y * y / (0.05 * (1.0 - m) + 0.004)) * pow(1.0 - m, 1.6) * step(0.0, x) * 1.4;
        c += vec3(1.0, 0.95, 0.85) * exp(-(x * x * 900.0 + y * y * 8.0));
    } else {
        float u = max(x, 0.0);
        // cauda de poeira: larga, curva e riscada
        float yd = y - 0.72 * u * u;
        float larg = 0.035 + 0.30 * u;
        float risco = 0.55 + 0.9 * n(vec2(u * 9.0 - t * 0.5, yd / larg * 5.0)) * n(vec2(u * 3.0, yd / larg * 11.0));
        float po = exp(-yd * yd / (larg * larg)) * pow(max(1.0 - u, 0.0), 1.7) * smoothstep(-0.03, 0.05, x);
        c += vec3(1.0, 0.86, 0.66) * po * risco * 0.75;
        // cauda de íons: fina, reta e azul
        float yi = y + 0.16 * u;
        float li = 0.018 + 0.09 * u;
        float fio = 0.35 + 1.3 * n(vec2(u * 16.0 - t * 2.2, yi / li * 2.5));
        c += vec3(0.30, 0.60, 1.0) * exp(-yi * yi / (li * li)) * pow(max(1.0 - u, 0.0), 1.2) * smoothstep(-0.02, 0.06, x) * fio * 0.8;
        float d = x * x * 18.0 + y * y * 1.0;
        c += vec3(0.55, 0.95, 0.85) * exp(-d / 0.02) * 0.8 + vec3(1.0) * exp(-d / 0.0018) * 1.3;
    }
    c *= forca * (1.0 - smoothstep(0.82, 1.0, abs(y))) * (1.0 - smoothstep(0.92, 1.0, abs(uv.x)));
    o = vec4(c, 1.0);
}
//@ estrelas.v
#version 300 es
layout(location = 0) in vec3 d;
layout(location = 1) in vec3 c;
layout(location = 2) in vec2 s;
uniform mat4 vp;
uniform vec3 cam;
uniform float t, escala;
out vec3 cor;
out float raios;
void main(){
    float pisca = 0.82 + 0.18 * sin(t * (1.3 + fract(s.y * 7.31) * 2.6) + s.y * 5.0);
    cor = c * pisca;
    raios = s.x > 9.0 ? 1.0 : 0.0;
    gl_PointSize = max(s.x * escala * (raios > 0.5 ? 0.9 + 0.1 * pisca : 1.0), 1.5);
    gl_Position = vp * vec4(cam + d * 60.0, 1.0);
}
//@ estrelas.f
#version 300 es
precision mediump float;
precision mediump sampler2D;
precision mediump samplerCube;
in vec3 cor;
in float raios;
out vec4 o;
void main(){
    vec2 q = gl_PointCoord * 2.0 - 1.0;
    float r2 = dot(q, q);
    float v;
    if (raios > 0.5) {
        float fim = max(1.0 - r2, 0.0);
        v = exp(-r2 * 60.0) * 1.5 + exp(-r2 * 9.0) * 0.28
          + (exp(-q.x * q.x * 500.0) + exp(-q.y * q.y * 500.0)) * fim * fim * fim * 0.55;
    } else {
        v = exp(-r2 * 3.5) * max(1.0 - r2 * r2, 0.0) * 1.15;
    }
    o = vec4(cor * v, 1.0);
}
//@ linhas.v
#version 300 es
layout(location = 0) in vec3 d;
layout(location = 1) in vec2 s;
uniform mat4 vp;
uniform vec3 cam;
out vec2 uv;
out float fase;
void main(){
    uv = s;
    fase = d.x * 9.0 + d.z * 7.0;
    gl_Position = vp * vec4(cam + d * 60.0, 1.0);
}
//@ linhas.f
#version 300 es
precision highp float;
precision mediump sampler2D;
precision mediump samplerCube;
uniform float t;
in vec2 uv;
in float fase;
out vec4 o;
void main(){
    float v = 1.0 - abs(uv.x);
    float dist = (uv.y - fract(t * 0.12 + fase)) * 6.0;
    float corre = exp(-dist * dist);
    o = vec4(vec3(0.36, 0.60, 1.0) * v * (0.52 + 0.55 * corre), 1.0);
}
