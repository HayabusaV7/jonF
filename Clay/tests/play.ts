// Plays the game with real key presses and checks the results.
// Video: clay test tests/play.ts --size 1280x720 --capture-video play.mp4 --no-cursor
import "../main";
import { MathUtils } from "three";
import { time } from "clay";
import { expect, type Page } from "clay/test";
import { motion, player } from "../src/player/player";
import { hud } from "../src/weapons/pistol";
import { targets } from "../src/world/targets";

let goalYaw = 0, goalPitch = 0, turning = 0;
export function fixedUpdate(): void {
    if (turning <= 0) return;
    let d = (goalYaw - motion.yaw) % (Math.PI * 2);
    if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2;
    motion.yaw += d * turning; motion.pitch = MathUtils.lerp(motion.pitch, goalPitch, turning);
}
function lookAt(x: number, y: number, z: number, speed = 0.09): void {
    const dx = x - player.position.x, dz = z - player.position.z;
    goalYaw = Math.atan2(-dx, -dz); goalPitch = Math.atan2(y - (player.position.y + 0.72), Math.hypot(dx, dz)); turning = speed;
}
async function shoot(page: Page): Promise<void> { await page.mouse.down(); await page.step(1); await page.mouse.up(); await page.step(11); }

export default async function test(page: Page): Promise<void> {
    await page.mouse.click(640, 360);                       // takes control of the mouse
    await page.step(70);
    const full = hud.getState().ammo;                       // the first click may fire
    lookAt(-1.35, 1.45, 1.0); await page.step(25);
    await page.keyboard.down("KeyW"); await page.step(22); await page.keyboard.up("KeyW");
    lookAt(-1.35, 1.50, 1.0); await page.step(75);
    lookAt(2.6, 1.3, 0.2); await page.step(20);
    await page.keyboard.down("KeyW"); await page.step(38); await page.keyboard.up("KeyW");
    let t = targets[1]; lookAt(t.center.x, t.center.y, t.center.z); await page.step(45);
    expect(hud.getState().red).toBe(true);
    const before = hud.getState().ammo;
    for (let i = 0; i < 3; i++) await shoot(page);
    expect(hud.getState().ammo).toBe(before - 3);
    expect(t.alive).toBe(false);                            // three hits knock a target down
    t = targets[2]; lookAt(t.center.x, t.center.y, t.center.z, 0.16); await page.step(24);
    for (let i = 0; i < 3; i++) await shoot(page);
    await page.keyboard.press("KeyR"); await page.step(100);
    expect(hud.getState().ammo).toBe(12);                   // reload fills the magazine
    t = targets[0]; lookAt(t.center.x, t.center.y, t.center.z, 0.14); await page.step(30);
    await page.keyboard.down("KeyQ"); await page.step(30);
    expect(time.timeScale).toBeLessThan(0.4);               // slow motion
    for (let i = 0; i < 3; i++) { await page.mouse.down(); await page.step(1); await page.mouse.up(); await page.step(44); }
    await page.keyboard.up("KeyQ"); await page.step(40);
    expect(time.timeScale).toBeGreaterThan(0.9);
    const floor = player.position.y;
    await page.keyboard.press("Space"); await page.step(10);
    expect(player.position.y).toBeGreaterThan(floor + 0.5); // jump
    await page.step(40);
    lookAt(-3.9, 1.5, -4.5); await page.step(70);
    turning = 0; motion.yaw = -Math.PI / 2; motion.pitch = 0;
    await page.keyboard.down("KeyW"); await page.step(150); await page.keyboard.up("KeyW");
    expect(player.position.x).toBeLessThan(6.8);            // walls hold
    expect(player.position.y).toBeGreaterThan(0.5);
    expect(full).toBeGreaterThan(10);
    console.log("all gameplay checks passed");
}
