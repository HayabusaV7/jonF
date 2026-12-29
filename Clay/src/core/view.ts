import { DepthTexture, HalfFloatType, MeshNormalMaterial, NearestFilter, PerspectiveCamera, Scene, ShaderMaterial, WebGLRenderTarget } from "three";
import { renderer } from "clay";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { SMAAPass } from "three/addons/postprocessing/SMAAPass.js";
import { VolumetricFogPass } from "three/addons/postprocessing/VolumetricFogPass.js";
import { NO_INK } from "./toon";

const VERTEX = `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;

// Draws dark ink lines wherever depth or surface direction jumps.
const INK = `
uniform sampler2D tDiffuse; uniform sampler2D tNormal; uniform sampler2D tDepth;
uniform vec2 texel; uniform float near; uniform float far; uniform float width;
varying vec2 vUv;
float dist(vec2 uv) { float d = texture2D(tDepth, uv).x; return near * far / (near + d * (far - near)); }
vec3 dir(vec2 uv) { return texture2D(tNormal, uv).xyz * 2.0 - 1.0; }
void main() {
    vec4 color = texture2D(tDiffuse, vUv);
    vec2 o = texel * width;
    float c = dist(vUv);
    float l = dist(vUv - vec2(o.x, 0.0)), r = dist(vUv + vec2(o.x, 0.0)), u = dist(vUv + vec2(0.0, o.y)), d = dist(vUv - vec2(0.0, o.y));
    float bend = max(abs(l + r - 2.0 * c), abs(u + d - 2.0 * c)) / c;
    vec3 n = dir(vUv);
    float turn = max(1.0 - dot(n, dir(vUv + vec2(o.x, 0.0))), 1.0 - dot(n, dir(vUv + vec2(0.0, o.y))));
    float ink = max(smoothstep(0.035, 0.070, bend), smoothstep(0.30, 0.55, turn) * 0.85);
    ink *= 1.0 - smoothstep(22.0, 45.0, c);
    gl_FragColor = vec4(mix(color.rgb, vec3(0.010, 0.005, 0.016), ink), color.a);
}`;

// Color grade: lift shadows toward violet, warm the lights, add a soft vignette.
const GRADE = `
uniform sampler2D tDiffuse; uniform float slow; varying vec2 vUv;
void main() {
    vec3 c = texture2D(tDiffuse, vUv).rgb;
    float l = dot(c, vec3(0.299, 0.587, 0.114));
    c += vec3(0.012, 0.008, 0.040) * (1.0 - smoothstep(0.0, 0.45, l));
    c = mix(c, c * vec3(1.05, 1.01, 0.96), smoothstep(0.35, 0.9, l));
    c = mix(vec3(l), c, 1.14 - slow * 0.45);
    vec2 p = vUv - 0.5;
    c *= 1.0 - dot(p, p) * (0.55 + slow * 0.8);
    gl_FragColor = vec4(c, 1.0);
}`;

export class View {
    readonly fog: VolumetricFogPass;
    private readonly camera: PerspectiveCamera;
    private readonly inkCamera = new PerspectiveCamera();
    private readonly composer: EffectComposer;
    private readonly lines: EffectComposer;
    readonly slow = { value: 0 };

    constructor(scene: Scene, camera: PerspectiveCamera) {
        this.camera = camera;
        camera.layers.enable(NO_INK);
        renderer.samples = 0;
        const w = Math.max(4, window.innerWidth), h = Math.max(4, window.innerHeight);
        const depth = new DepthTexture(w, h);
        const target = new WebGLRenderTarget(w, h, { minFilter: NearestFilter, magFilter: NearestFilter, depthTexture: depth });
        this.lines = new EffectComposer(renderer, target);
        this.lines.renderToScreen = false;
        this.lines.addPass(new RenderPass(scene, this.inkCamera, new MeshNormalMaterial(), 0x8080ff, 1));

        this.composer = new EffectComposer(renderer, new WebGLRenderTarget(w, h, { type: HalfFloatType }));
        this.composer.addPass(new RenderPass(scene, camera));
        this.fog = new VolumetricFogPass(scene, camera, { color: 0x2a2140, density: 0.034, maxDistance: 24, steps: 28, anisotropy: 0.55 });
        this.composer.addPass(this.fog);
        const material = new ShaderMaterial({
            uniforms: {
                tDiffuse: { value: target.texture }, tNormal: { value: target.texture }, tDepth: { value: depth },
                texel: { value: [1 / w, 1 / h] }, near: { value: camera.near }, far: { value: camera.far }, width: { value: Math.max(1, h / 900) },
            },
            vertexShader: VERTEX, fragmentShader: INK,
        });
        this.composer.addPass(new ShaderPass(material));
        this.composer.addPass(new SMAAPass());
        this.composer.addPass(new OutputPass());
        const grade = new ShaderPass(new ShaderMaterial({ uniforms: { tDiffuse: { value: target.texture }, slow: this.slow }, vertexShader: VERTEX, fragmentShader: GRADE }));
        this.composer.addPass(grade);
    }

    render(dt: number): void {
        const c = this.inkCamera;
        this.camera.getWorldPosition(c.position);
        this.camera.getWorldQuaternion(c.quaternion);
        c.fov = this.camera.fov; c.near = this.camera.near; c.far = this.camera.far; c.aspect = this.camera.aspect;
        c.updateProjectionMatrix();
        this.lines.render(dt);
        this.composer.render(dt);
    }
}
