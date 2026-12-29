// Pictures for review: clay test tests/look.ts --size 1280x720
import "../main";
import type { Page } from "clay/test";
import { motion, player } from "../src/player/player";
import { testing } from "../src/weapons/pistol";
import { targets } from "../src/world/targets";

function face(x: number, z: number, tx: number, ty: number, tz: number): void {
    player.position.set(x, 0.92, z);
    const dx = tx - x, dz = tz - z;
    motion.yaw = Math.atan2(-dx, -dz); motion.pitch = Math.atan2(ty - 1.62, Math.hypot(dx, dz));
}
export default async function test(page: Page): Promise<void> {
    await page.step(20);
    face(0.6, 4.7, -1.2, 1.35, -1); await page.step(6); await page.screenshot({ path: "1_room.png" });
    testing.hide(true);
    face(-0.95, 2.15, -1.35, 1.42, 1.0); await page.step(8); await page.screenshot({ path: "2_girl.png" });
    face(-0.90, 1.80, -1.35, 1.60, 1.0); await page.step(8); await page.screenshot({ path: "2b_face.png" });
    face(-0.3, 3.7, -1.35, 0.95, 1.0); await page.step(8); await page.screenshot({ path: "2c_full.png" });
    testing.hide(false);
    const t = targets[1].center; face(3.2, -0.6, t.x, t.y, t.z); await page.step(12); await page.screenshot({ path: "3_red.png" });
    testing.fireNow(); await page.step(2); await page.screenshot({ path: "4_fire.png" });
    await page.step(30); testing.setReload(0.52); await page.step(1); await page.screenshot({ path: "5_reload.png" });
    await page.step(100);
    face(-3.6, -0.9, -3.9, 1.5, -4.5); await page.step(6); await page.screenshot({ path: "6_bar.png" });
    face(3.0, 0.8, 6.0, 1.7, -0.9); await page.step(6); await page.screenshot({ path: "7_window.png" });
}
