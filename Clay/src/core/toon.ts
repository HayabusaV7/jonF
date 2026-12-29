import { AnimationClip, BackSide, DataTexture, Mesh, MeshBasicMaterial, MeshStandardMaterial, MeshToonMaterial, NearestFilter, Object3D, RepeatWrapping, SRGBColorSpace, Texture } from "three";

/** Light bands. Each entry is how bright that step is, from shadow to full light. */
function ramp(steps: number[]): DataTexture {
    const data = new Uint8Array(steps.length * 4);
    for (let i = 0; i < steps.length; i++) {
        const v = Math.round(steps[i] * 255);
        data[i * 4] = v; data[i * 4 + 1] = v; data[i * 4 + 2] = v; data[i * 4 + 3] = 255;
    }
    const texture = new DataTexture(data, steps.length, 1);
    texture.minFilter = NearestFilter; texture.magFilter = NearestFilter; texture.needsUpdate = true;
    return texture;
}
export const RAMP = ramp([0.30, 0.30, 0.30, 0.30, 0.36, 0.74, 1, 1]);
export const RAMP_FACE = ramp([0.72, 0.72, 0.76, 0.86, 1, 1, 1, 1]);

export const OUTLINE = new MeshBasicMaterial({ color: 0x0b0610 });
/** Meshes on this layer are left out of the ink-line pass. */
export const NO_INK = 1;

export function toon(color: number, map: Texture | null = null, glow = 0): MeshToonMaterial {
    return new MeshToonMaterial({ color, map, gradientMap: RAMP, emissive: glow > 0 ? color : 0x000000, emissiveIntensity: glow });
}

/** Swap a loaded model to cel shading, keeping its textures. */
export function celShade(root: Object3D, brighten = 1): void {
    root.traverse((object: Object3D): void => {
        if (!(object instanceof Mesh)) return;
        const name = object.name;
        object.frustumCulled = false;
        if (name.endsWith("_Outline")) {
            object.material = OUTLINE;
            object.layers.set(NO_INK);
            return;
        }
        object.castShadow = true;
        object.receiveShadow = true;
        const source = object.material;
        if (source instanceof MeshStandardMaterial) {
            const isFace = name.includes("Head_Flesh") || name.includes("Eye");
            const next = new MeshToonMaterial({ map: source.map, gradientMap: isFace ? RAMP_FACE : RAMP });
            if (isFace) next.color.setRGB(0.95, 0.87, 1.36); else next.color.setScalar(brighten);
            if (name.includes("Eye")) {
                next.alphaTest = 0.5;
                object.castShadow = false;
                object.layers.set(NO_INK);
            }
            object.material = next;
        }
    });
}

export function findClip(clips: AnimationClip[], name: string): AnimationClip {
    for (const clip of clips) {
        if (clip.name === name) return clip;
    }
    throw new Error(`missing animation ${name}`);
}

/** Small painted pixel textures. `paint` returns red, green and blue from 0 to 255. */
export function pixels(width: number, height: number, paint: (x: number, y: number) => number[]): DataTexture {
    const data = new Uint8Array(width * height * 4);
    for (let y = 0; y < height; y++) {
        for (let x = 0; x < width; x++) {
            const c = paint(x, y);
            const i = (y * width + x) * 4;
            data[i] = c[0]; data[i + 1] = c[1]; data[i + 2] = c[2]; data[i + 3] = 255;
        }
    }
    const texture = new DataTexture(data, width, height);
    texture.colorSpace = SRGBColorSpace;
    texture.wrapS = RepeatWrapping; texture.wrapT = RepeatWrapping;
    texture.magFilter = NearestFilter; texture.generateMipmaps = true; texture.anisotropy = 8;
    texture.needsUpdate = true;
    return texture;
}
export function hash(x: number, y: number, seed = 0): number {
    const s = Math.sin(x * 127.1 + y * 311.7 + seed * 17.3) * 43758.5453;
    return s - Math.floor(s);
}
export const BACK = BackSide;
