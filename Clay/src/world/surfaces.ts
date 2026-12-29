import { hash, pixels, toon } from "../core/toon";

const mixc = (a: number[], b: number[], t: number): number[] => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const step = (v: number, n: number): number => Math.round(v * n) / n;

function planks(base: number[], dark: number[], light: number[], seed: number): ReturnType<typeof pixels> {
    return pixels(64, 64, (x, y) => {
        const board = Math.floor(x / 16), end = (y + board * 23) % 64;
        if (x % 16 === 0 || end === 0) return dark;
        const tone = hash(board, Math.floor((y + board * 23) / 64), seed) * 0.35;
        const grain = hash(x, Math.floor(y / 11) + board * 7, seed + 1);
        let c = mixc(base, dark, step(tone, 5));
        if (grain > 0.82) c = mixc(c, dark, 0.35);
        if (grain < 0.10 || x % 16 === 1) c = mixc(c, light, 0.45);
        return c;
    });
}
function stone(base: number[], dark: number[], light: number[], seed: number): ReturnType<typeof pixels> {
    return pixels(64, 64, (x, y) => {
        const row = Math.floor(y / 16), sx = (x + (row % 2) * 16) % 64, col = Math.floor(sx / 32);
        if (y % 16 === 0 || sx % 32 === 0) return dark;
        let c = mixc(base, dark, step(hash(col, row, seed) * 0.4, 5));
        if (y % 16 === 15 || sx % 32 === 1) c = mixc(c, light, 0.5);
        if (y % 16 === 1 || sx % 32 === 31) c = mixc(c, dark, 0.4);
        if (hash(x, y, seed + 2) > 0.93) c = mixc(c, dark, 0.3);
        return c;
    });
}
export const WOOD = toon(0xffffff, planks([150, 92, 54], [74, 40, 30], [196, 134, 82], 1));
export const WOOD_DARK = toon(0xffffff, planks([96, 56, 40], [48, 26, 26], [136, 86, 58], 2));
export const FLOOR = toon(0xffffff, planks([134, 88, 62], [66, 40, 38], [170, 118, 82], 3));
export const STONE = toon(0xffffff, stone([122, 116, 140], [62, 54, 82], [164, 160, 180], 4));
export const PLASTER = toon(0xffffff, pixels(64, 64, (x, y) => {
    const n = hash(Math.floor(x / 4), Math.floor(y / 3), 5);
    return n > 0.90 ? [190, 164, 140] : n < 0.07 ? [226, 206, 178] : [212, 188, 160];
}));
export const IRON = toon(0x3a3a4c);
export const BRASS = toon(0xd9a441);
export const LAMP = toon(0xffc060, null, 2.2);
export const CLOTH_RED = toon(0xa8323a);
export const PAPER = toon(0xe8d8ae);
export const STAR = toon(0xf0e4c8);
