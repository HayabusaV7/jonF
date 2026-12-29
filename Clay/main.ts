import "./index.css";
import { renderer, scene } from "clay";
import "./src/world/tavern";
import "./src/world/targets";
import "./src/characters/people";
import "./src/ui/hud";
import { View } from "./src/core/view";
import { camera, motion, placeCamera, updatePlayer } from "./src/player/player";
import { poseWeapon, updatePistol } from "./src/weapons/pistol";

renderer.camera = camera;
export const view = new View(scene, camera);

export function update(dt: number): void {
    updatePlayer(dt);
    placeCamera(dt);
    updatePistol(dt);
}
export function lateUpdate(dt: number): void {
    poseWeapon(dt);
    view.slow.value = motion.slow;
    view.render(dt);
}
