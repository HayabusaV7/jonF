import { AudioListener, PerspectiveCamera } from "three";
import { AudioBuffer, audio } from "clay";

// Placeholder sounds made in code. Swap them for ElevenLabs files later.
const RATE = 32000;
const listener = new AudioListener();
export function attachEars(camera: PerspectiveCamera): void { camera.add(listener); }

function make(seconds: number, wave: (t: number) => number): AudioBuffer {
    const count = Math.floor(seconds * RATE);
    const clip = listener.context.createBuffer(1, count, RATE);
    const data = clip.getChannelData(0);
    for (let i = 0; i < count; i++) data[i] = Math.max(-1, Math.min(1, wave(i / RATE)));
    return clip;
}
const noise = (): number => Math.random() * 2 - 1;
let low = 0;
const rumble = (): number => { low += (noise() - low) * 0.12; return low * 3; };
const sweep = (t: number, from: number, to: number, speed: number): number => Math.sin(2 * Math.PI * (to * t + (from - to) * (1 - Math.exp(-t * speed)) / speed));

export const SOUND = {
    fire: make(0.42, (t) => 0.75 * sweep(t, 1500, 90, 26) * Math.exp(-t * 13) + 0.7 * noise() * Math.exp(-t * 60) + 0.9 * rumble() * Math.exp(-t * 11)),
    empty: make(0.06, (t) => 0.35 * noise() * Math.exp(-t * 120)),
    magOut: make(0.16, (t) => 0.4 * noise() * Math.exp(-t * 70) + 0.22 * sweep(t, 700, 240, 20) * Math.exp(-t * 26)),
    magIn: make(0.20, (t) => 0.5 * noise() * Math.exp(-t * 90) + 0.3 * sweep(t, 260, 900, 16) * Math.exp(-t * 18)),
    slide: make(0.18, (t) => 0.45 * noise() * (Math.exp(-t * 60) + (t > 0.07 ? Math.exp(-(t - 0.07) * 90) : 0))),
    wood: make(0.20, (t) => 0.6 * sweep(t, 320, 130, 30) * Math.exp(-t * 24) + 0.35 * noise() * Math.exp(-t * 80)),
    down: make(0.40, (t) => 0.4 * Math.sin(2 * Math.PI * 1320 * t) * Math.exp(-t * 9) + 0.25 * Math.sin(2 * Math.PI * 1980 * t) * Math.exp(-t * 12)),
    step: make(0.10, (t) => 0.35 * rumble() * Math.exp(-t * 45) + 0.10 * noise() * Math.exp(-t * 90)),
};
export function play(clip: AudioBuffer, volume = 1, rate = 1): void { audio.playOneShot(clip, volume, undefined, rate); }
