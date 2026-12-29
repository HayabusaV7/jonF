import { Euler, MathUtils, Object3D, PerspectiveCamera, Vector3 } from "three";
import { CharacterController, input, scene, time } from "clay";
import { world } from "clay/physics";
import { EYE_HEIGHT, FOV, GRAVITY, JUMP_HEIGHT, MOUSE_SENSITIVITY, PISTOL, SLOW_MOTION, SPRINT_SPEED, WALK_SPEED } from "../settings";
import { attachEars, play, SOUND } from "../core/sound";

world.gravity = { x: 0, y: GRAVITY, z: 0 };
export const camera = new PerspectiveCamera(FOV, 1, 0.03, 200);
export const player = new Object3D();
player.name = "PLY_Jon";
player.position.set(0.2, 1.0, 4.6);
scene.add(player, camera);
attachEars(camera);
const body = new CharacterController(player, { radius: 0.32, height: 1.75, skinWidth: 0.02, snapToGround: 0.2 });
export const playerCollider = body.collider;

/** Shared with the weapon, so it can sway, bob and slow the aim over a target. */
export const motion = { yaw: 0, pitch: 0, turnX: 0, turnY: 0, speed: 0, grounded: true, stride: 0, zoom: 0, aimFriction: 1, kick: 0, landed: 0, slow: 0 };
const velocity = new Vector3(), wish = new Vector3(), delta = new Vector3();
const look = new Euler(0, 0, 0, "YXZ");
let air = 0, dip = 0, step = 0;

function key(a: boolean, b: boolean): number { return (a ? 1 : 0) - (b ? 1 : 0); }

export function updatePlayer(dt: number): void {
    
    if (input.pointer.justPressed(0) && !input.pointer.locked) input.pointer.lock();
    const pad = input.gamepads.length > 0 ? input.gamepads[0] : undefined;
    const real = dt / Math.max(0.05, time.timeScale);
    let lookX = input.pointer.locked ? input.pointer.movementX * MOUSE_SENSITIVITY : 0, lookY = input.pointer.locked ? input.pointer.movementY * MOUSE_SENSITIVITY : 0;
    let ahead = key(input.keyboard.isDown("KeyW"), input.keyboard.isDown("KeyS")), right = key(input.keyboard.isDown("KeyD"), input.keyboard.isDown("KeyA"));
    if (pad !== undefined) {
        const curve = (v: number): number => Math.abs(v) < 0.14 ? 0 : v * Math.abs(v);
        lookX += curve(pad.axes[2]) * 3.4 * real; lookY += curve(pad.axes[3]) * 2.4 * real;
        if (Math.hypot(pad.axes[0], pad.axes[1]) > 0.18) { right += pad.axes[0]; ahead -= pad.axes[1]; }
    }
    const aim = motion.aimFriction * MathUtils.lerp(1, PISTOL.zoomFov / FOV, motion.zoom);
    motion.turnX = lookX * aim; motion.turnY = lookY * aim;
    motion.yaw -= motion.turnX;
    motion.pitch = MathUtils.clamp(motion.pitch - motion.turnY, -1.48, 1.48);

    const sprint = (input.keyboard.isDown("ShiftLeft") || (pad !== undefined && pad.buttons[10].pressed)) && ahead > 0 && motion.zoom < 0.2;
    const top = sprint ? SPRINT_SPEED : WALK_SPEED * (1 - motion.zoom * 0.45);
    const sin = Math.sin(motion.yaw), cos = Math.cos(motion.yaw);
    wish.set(right * cos - ahead * sin, 0, -right * sin - ahead * cos).clampLength(0, 1).multiplyScalar(top);
    const grip = 1 - Math.exp(-(body.isGrounded ? 13 : 2.6) * dt);
    velocity.x += (wish.x - velocity.x) * grip; velocity.z += (wish.z - velocity.z) * grip;
    air = body.isGrounded ? 0 : air + dt;
    if ((input.keyboard.justPressed("Space") || (pad !== undefined && pad.buttons[0].justPressed)) && air < 0.10) { velocity.y = Math.sqrt(-2 * GRAVITY * JUMP_HEIGHT); air = 1; }
    const fell = velocity.y;
    const rise = velocity.y * dt + 0.5 * GRAVITY * dt * dt;
    velocity.y += GRAVITY * dt;
    const x = player.position.x, z = player.position.z;
    body.move(delta.set(velocity.x * dt, rise, velocity.z * dt));
    if (body.isGrounded && velocity.y < 0) {
        if (!motion.grounded && fell < -3) { dip = Math.min(0.14, -fell * 0.014); play(SOUND.step, 0.9, 0.7); motion.landed = 1; }
        velocity.y = 0;
    }
    motion.grounded = body.isGrounded;
    motion.speed = dt > 0 ? Math.hypot(player.position.x - x, player.position.z - z) / dt : 0;
    if (motion.grounded) motion.stride += motion.speed * dt * 1.55;
    if (Math.floor(motion.stride / Math.PI) !== step) { step = Math.floor(motion.stride / Math.PI); if (motion.speed > 1) play(SOUND.step, 0.35, 0.9 + Math.random() * 0.25); }
    if (player.position.y < -10) { player.position.set(0.2, 1.2, 4.6); velocity.set(0, 0, 0); }

    // hold Q for slow motion
    const wantSlow = input.keyboard.isDown("KeyQ") ? 1 : 0;
    motion.slow = MathUtils.damp(motion.slow, wantSlow, 10, real);
    time.timeScale = MathUtils.lerp(1, SLOW_MOTION, motion.slow);
}
export function placeCamera(dt: number): void {
    dip = MathUtils.damp(dip, 0, 9, dt);
    motion.kick = MathUtils.damp(motion.kick, 0, 11, dt);
    motion.landed = MathUtils.damp(motion.landed, 0, 8, dt);
    const bob = Math.abs(Math.sin(motion.stride)) * 0.022 * Math.min(1, motion.speed / WALK_SPEED) * (1 - motion.zoom * 0.8);
    camera.position.set(player.position.x, player.position.y + EYE_HEIGHT - dip + bob, player.position.z);
    look.set(motion.pitch + motion.kick, motion.yaw, 0);
    camera.quaternion.setFromEuler(look);
    const fov = MathUtils.lerp(FOV, PISTOL.zoomFov, motion.zoom);
    if (Math.abs(camera.fov - fov) > 0.01) { camera.fov = fov; camera.updateProjectionMatrix(); }
}
