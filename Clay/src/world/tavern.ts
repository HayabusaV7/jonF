import { CircleGeometry, Color, DirectionalLight, DoubleSide, HemisphereLight, Mesh, MeshBasicMaterial, PCFShadowMap, PointLight, SphereGeometry } from "three";
import { renderer, scene } from "clay";
import { hash, pixels, toon } from "../core/toon";
import { block, level, round } from "./build";
import { BRASS, CLOTH_RED, FLOOR, IRON, LAMP, PAPER, PLASTER, STAR, STONE, WOOD, WOOD_DARK } from "./surfaces";

const W = 14, D = 12, H = 4.6, X = W / 2, Z = D / 2;

// ---- shell: floor, walls, ceiling, beams
block("SM_Tavern_Floor", W + 0.6, 0.2, D + 0.6, FLOOR, { x: 0, y: -0.2, z: 0 });
block("SM_Tavern_Ceiling", W + 1.2, 0.5, D + 1.2, WOOD_DARK, { x: 0, y: H, z: 0 });
block("SM_Tavern_Wall_Back", W + 0.6, H + 0.2, 0.3, PLASTER, { x: 0, y: 0, z: -Z - 0.15 });
block("SM_Tavern_Wall_Front", W + 0.6, H + 0.2, 0.3, PLASTER, { x: 0, y: 0, z: Z + 0.15 });
block("SM_Tavern_Wall_Left", 0.3, H + 0.2, D + 0.4, PLASTER, { x: -X - 0.15, y: 0, z: 0 });
for (const [n, z] of [["Back", -Z + 0.12], ["Front", Z - 0.12]] as [string, number][]) block("SM_Tavern_Footing_" + n, W, 0.9, 0.24, STONE, { x: 0, y: 0, z });
block("SM_Tavern_Footing_Left", 0.24, 0.9, D - 0.48, STONE, { x: -X + 0.12, y: 0, z: 0 });

// right wall is built around three tall windows
const BAYS = [-3.6, 0, 3.6], WIN = 1.7, SILL = 1.0, TOP = 3.5;
block("SM_Tavern_Wall_Right_Low", 0.4, SILL, D, STONE, { x: X + 0.1, y: 0, z: 0 });
block("SM_Tavern_Wall_Right_High", 0.3, H - TOP + 0.2, D + 0.4, PLASTER, { x: X + 0.15, y: TOP, z: 0 });
const edges = [-Z, BAYS[0] - WIN / 2, BAYS[0] + WIN / 2, BAYS[1] - WIN / 2, BAYS[1] + WIN / 2, BAYS[2] - WIN / 2, BAYS[2] + WIN / 2, Z];
for (let i = 0; i < 4; i++) {
    const a = edges[i * 2], b = edges[i * 2 + 1];
    block("SM_Tavern_Wall_Right_Pier_0" + (i + 1), 0.3, TOP - SILL, b - a, PLASTER, { x: X + 0.15, y: SILL, z: (a + b) / 2 });
}
for (let i = 0; i < 3; i++) {
    const z = BAYS[i], n = "SM_Tavern_Window_0" + (i + 1);
    block(n + "_Sill", 0.55, 0.1, WIN + 0.3, WOOD_DARK, { x: X + 0.05, y: SILL, z });
    block(n + "_Lintel", 0.42, 0.18, WIN + 0.3, WOOD_DARK, { x: X + 0.1, y: TOP - 0.18, z });
    for (const s of [-1, 1]) block(n + (s < 0 ? "_Jamb_L" : "_Jamb_R"), 0.36, TOP - SILL - 0.28, 0.12, WOOD_DARK, { x: X + 0.12, y: SILL + 0.1, z: z + s * (WIN / 2 - 0.02) });
    block(n + "_Mullion", 0.08, TOP - SILL - 0.28, 0.07, WOOD_DARK, { x: X + 0.15, y: SILL + 0.1, z });
    for (const y of [1.85, 2.6]) block(n + "_Bar_" + Math.round(y * 100), 0.07, 0.06, WIN - 0.1, WOOD_DARK, { x: X + 0.15, y, z });
}
for (let i = 0; i < 5; i++) {
    const z = -4.8 + i * 2.4;
    block("SM_Tavern_Beam_0" + (i + 1), W, 0.3, 0.26, WOOD_DARK, { x: 0, y: H - 0.3, z, solid: false });
}
for (const x of [-2.6, 2.6]) for (const z of [-2.4, 2.4]) {
    const n = "SM_Tavern_Post_" + (x < 0 ? "L" : "R") + (z < 0 ? "_Back" : "_Front");
    block(n + "_Base", 0.46, 0.22, 0.46, STONE, { x, y: 0, z });
    block(n, 0.28, H - 0.52, 0.28, WOOD_DARK, { x, y: 0.22, z });
    block(n + "_Cap", 0.60, 0.16, 0.40, WOOD_DARK, { x, y: H - 0.46, z, solid: false });
}

// ---- bar
const BZ = -3.3;
block("SM_Bar_Base", 5.0, 0.98, 0.62, WOOD, { x: -4.1, y: 0, z: BZ });
block("SM_Bar_Top", 5.2, 0.09, 0.82, WOOD_DARK, { x: -4.1, y: 0.98, z: BZ });
block("SM_Bar_Rail", 5.0, 0.05, 0.06, BRASS, { x: -4.1, y: 0.16, z: BZ + 0.36, solid: false });
for (let i = 0; i < 3; i++) {
    const y = 1.35 + i * 0.72;
    block("SM_Bar_Shelf_0" + (i + 1), 4.4, 0.06, 0.34, WOOD_DARK, { x: -4.2, y, z: -Z + 0.17, solid: false });
    for (let k = 0; k < 11; k++) {
        const r = hash(k, i, 3), tint = [0x4fd6c0, 0xe8703a, 0x9a5bd6, 0x8fd65b, 0xd6b45b][Math.floor(hash(k, i, 8) * 5)];
        const h = 0.20 + r * 0.16, bx = -6.2 + k * 0.4 + (r - 0.5) * 0.08, n = `SM_Bottle_${i + 1}_${k + 1}`;
        round(n, 0.055, 0.065, h, 7, toon(tint, null, 0.35), { x: bx, y: y + 0.06, z: -Z + 0.17, solid: false });
        round(n + "_Neck", 0.020, 0.032, 0.10, 6, toon(tint, null, 0.35), { x: bx, y: y + 0.06 + h, z: -Z + 0.17, solid: false });
    }
}
function mug(n: string, x: number, y: number, z: number): void {
    round(n, 0.050, 0.055, 0.14, 8, WOOD, { x, y, z, solid: false });
    round(n + "_Band", 0.056, 0.058, 0.02, 8, IRON, { x, y: y + 0.03, z, solid: false });
    round(n + "_Foam", 0.046, 0.050, 0.03, 8, STAR, { x, y: y + 0.135, z, solid: false });
    block(n + "_Handle", 0.045, 0.08, 0.02, WOOD, { x: x + 0.07, y: y + 0.03, z, solid: false });
}
mug("SM_Mug_01", -2.6, 1.07, BZ + 0.15); mug("SM_Mug_02", -5.0, 1.07, BZ + 0.1); mug("SM_Mug_03", -5.4, 1.07, BZ + 0.2);
function stool(n: string, x: number, z: number): void {
    round(n + "_Seat", 0.20, 0.19, 0.07, 8, WOOD, { x, y: 0.62, z });
    round(n + "_Leg", 0.045, 0.06, 0.60, 6, WOOD_DARK, { x, y: 0.02, z });
    round(n + "_Foot", 0.17, 0.19, 0.03, 8, IRON, { x, y: 0, z, solid: false });
}
for (let i = 0; i < 4; i++) stool("SM_Stool_0" + (i + 1), -5.8 + i * 1.15, BZ + 0.95);

// ---- tables and benches
function table(n: string, x: number, z: number, ry: number): void {
    const c = Math.cos(ry), sn = Math.sin(ry);
    const at = (u: number, v: number): number[] => [x + u * c + v * sn, z - u * sn + v * c];
    block(n + "_Top", 1.9, 0.08, 0.9, WOOD, { x, y: 0.74, z, ry });
    for (const u of [-0.75, 0.75]) { const p = at(u, 0); block(`${n}_Leg_${u < 0 ? "L" : "R"}`, 0.12, 0.74, 0.62, WOOD_DARK, { x: p[0], y: 0, z: p[1], ry }); }
    for (const v of [-0.78, 0.78]) {
        const p = at(0, v), b = `${n}_Bench_${v < 0 ? "Back" : "Front"}`;
        block(b, 1.7, 0.06, 0.32, WOOD, { x: p[0], y: 0.42, z: p[1], ry });
        for (const u of [-0.65, 0.65]) { const l = at(u, v); block(`${b}_Leg_${u < 0 ? "L" : "R"}`, 0.08, 0.42, 0.26, WOOD_DARK, { x: l[0], y: 0, z: l[1], ry, solid: false }); }
    }
}
table("SM_Table_01", -4.9, 2.9, 0.0); table("SM_Table_02", 4.9, 3.3, Math.PI / 2 + 0.06);
mug("SM_Mug_04", -5.3, 0.82, 2.8); mug("SM_Mug_05", -4.5, 0.82, 3.1); mug("SM_Mug_06", 4.8, 0.82, 3.7);
function barrel(n: string, x: number, z: number, y = 0): void {
    round(n + "_Low", 0.33, 0.27, 0.42, 10, WOOD, { x, y, z }); round(n + "_High", 0.27, 0.33, 0.42, 10, WOOD, { x, y: y + 0.42, z });
    round(n + "_Hoop_01", 0.315, 0.305, 0.05, 10, IRON, { x, y: y + 0.16, z, solid: false }); round(n + "_Hoop_02", 0.305, 0.315, 0.05, 10, IRON, { x, y: y + 0.63, z, solid: false });
}
barrel("SM_Barrel_01", -0.9, -5.35); barrel("SM_Barrel_02", -0.15, -5.45); barrel("SM_Barrel_03", 6.3, 5.3); barrel("SM_Barrel_04", -6.4, 5.3);

// ---- lanterns hang from the beams on chains
function lantern(n: string, x: number, z: number, power: number): void {
    const y = 2.75;
    block(n + "_Chain", 0.025, H - 0.3 - y - 0.36, 0.025, IRON, { x, y: y + 0.36, z, solid: false });
    round(n + "_Roof", 0.05, 0.19, 0.12, 6, IRON, { x, y: y + 0.24, z, solid: false });
    round(n + "_Glass", 0.13, 0.11, 0.22, 6, LAMP, { x, y: y + 0.03, z, solid: false }).castShadow = false;
    round(n + "_Base", 0.15, 0.12, 0.04, 6, IRON, { x, y, z, solid: false });
    const light = new PointLight(0xffa457, power, 8.5, 1.6);
    light.position.set(x, y + 0.05, z);
    level.add(light);
}
lantern("SM_Lantern_01", -4.4, -2.4, 9); lantern("SM_Lantern_02", 0, 0, 10); lantern("SM_Lantern_03", 4.3, -2.4, 8); lantern("SM_Lantern_04", -4.4, 2.4, 8);

// ---- guild board and banners, all fixed to walls
block("SM_Guild_Board", 0.08, 1.4, 2.2, WOOD, { x: -X + 0.04, y: 1.15, z: 0.3 });
for (const [i, y] of [[1, 1.07], [2, 2.55]]) block("SM_Guild_Board_Trim_0" + i, 0.12, 0.1, 2.4, WOOD_DARK, { x: -X + 0.06, y, z: 0.3, solid: false });
for (let i = 0; i < 6; i++) block("SM_Guild_Notice_0" + (i + 1), 0.012, 0.36 + hash(i, 1) * 0.12, 0.26, PAPER, { x: -X + 0.086, y: 1.28 + Math.floor(i / 3) * 0.58 + hash(i, 2) * 0.05, z: -0.42 + (i % 3) * 0.70, rx: (hash(i, 4) - 0.5) * 0.16, solid: false });
const flag = toon(0xffffff, pixels(32, 64, (x, y) => {
    const u = x - 15.5, v = (y - 36) * 0.9, r = Math.hypot(u, v), a = Math.atan2(v, u);
    if (r < 4.4 + 6.5 * Math.pow(Math.abs(Math.cos(2 * a)), 5) + 2.5 * Math.pow(Math.abs(Math.sin(2 * a)), 7)) return r < 2.6 ? [226, 70, 47] : [243, 233, 210];
    if (x < 3 || x > 28) return [217, 164, 65];
    return (x + y) % 9 === 0 ? [92, 30, 74] : [112, 38, 88];
}));
function banner(n: string, x: number, z: number): void {
    block(n + "_Rod", 1.3, 0.06, 0.06, BRASS, { x, y: 3.86, z: z + 0.07, solid: false });
    const cloth = block(n, 1.1, 2.0, 0.03, flag, { x, y: 1.88, z: z + 0.05, solid: false });
    const uv = cloth.geometry.getAttribute("uv");
    if (uv !== undefined) for (let i = 16; i < 24; i++) uv.setXY(i, uv.getX(i) / 1.1, uv.getY(i) / 2.0);
}
banner("SM_Banner_01", 1.0, -Z); banner("SM_Banner_02", 6.0, -Z);
block("SM_Rug", 3.4, 0.015, 2.2, CLOTH_RED, { x: 0, y: 0, z: 1.1, solid: false }); block("SM_Rug_Trim", 3.0, 0.004, 1.8, toon(0x7a1f3a), { x: 0, y: 0.015, z: 1.1, solid: false });
block("SM_Door", 1.2, 2.3, 0.1, WOOD, { x: 0.2, y: 0, z: Z - 0.29 }); block("SM_Door_Frame_Top", 1.6, 0.2, 0.2, WOOD_DARK, { x: 0.2, y: 2.3, z: Z - 0.3 });
for (const s of [-1, 1]) block("SM_Door_Frame_" + (s < 0 ? "L" : "R"), 0.2, 2.3, 0.2, WOOD_DARK, { x: 0.2 + s * 0.7, y: 0, z: Z - 0.3 });
round("SM_Door_Handle", 0.04, 0.04, 0.05, 6, BRASS, { x: -0.22, y: 1.05, z: Z - 0.36, rx: Math.PI / 2, solid: false });

// ---- outside: violet sky, two moons and far towers
scene.background = new Color(0x7a5cc4);
function disc(n: string, r: number, color: number, x: number, y: number, z: number): void {
    const m = new Mesh(new CircleGeometry(r, 24), new MeshBasicMaterial({ color, side: DoubleSide, fog: false }));
    m.name = n; m.position.set(x, y, z); m.lookAt(0, 1.6, 0); m.layers.set(1); scene.add(m);
}
disc("SKY_Moon_Large", 13, 0xffd9c2, 90, 34, -34); disc("SKY_Moon_Small", 5, 0x9ff0e0, 92, 40, 8);
const far = new MeshBasicMaterial({ color: 0x5a3f9c }), nearer = new MeshBasicMaterial({ color: 0x46307e });
for (let i = 0; i < 26; i++) {
    const a = -1.1 + i * 0.088, dist = i % 2 === 0 ? 74 : 56, h = 46 + hash(i, 1) * 16, w = 3 + hash(i, 2) * 4;
    const t = round("SKY_Tower_" + (i + 1), w * 0.36, w * 0.62, h, 6, i % 2 === 0 ? far : nearer, { x: Math.cos(a) * dist, y: -48, z: Math.sin(a) * dist, solid: false });
    const roof = round(`SKY_Tower_${i + 1}_Roof`, 0, w * 0.5, w * 1.2, 6, i % 2 === 0 ? far : nearer, { x: Math.cos(a) * dist, y: -48 + h, z: Math.sin(a) * dist, solid: false });
    for (const m of [t, roof]) { m.castShadow = false; m.layers.set(1); }
}
const planet = new Mesh(new SphereGeometry(60, 24, 12), nearer);
planet.name = "SKY_Hills"; planet.position.set(95, -56, 0); planet.layers.set(1); scene.add(planet);

// ---- light
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = PCFShadowMap;
scene.add(new HemisphereLight(0xcdbcff, 0x8a6a58, 2.1));
const sun = new DirectionalLight(0xffc08a, 6.5);
sun.position.set(16, 11, 5);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.015;
sun.shadow.camera.left = -10; sun.shadow.camera.right = 10; sun.shadow.camera.top = 9; sun.shadow.camera.bottom = -9; sun.shadow.camera.near = 1; sun.shadow.camera.far = 40;
scene.add(sun, sun.target);
const fill = new DirectionalLight(0xffe2cf, 1.5);   // soft light from behind the player side, no shadow
fill.position.set(-3, 5, 9);
scene.add(fill, fill.target);
