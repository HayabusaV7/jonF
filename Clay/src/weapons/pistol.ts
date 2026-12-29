import { BoxGeometry, Color, Group, MathUtils, Mesh, MeshBasicMaterial, PointLight, Quaternion, Vector3 } from "three";
import { ColorSequence, NumberRange, NumberSequence, ParticleEmitter, ParticleEmitterShape, assets, input, scene } from "clay";
import { QueryFilterFlags, Ray, world } from "clay/physics";
import { createStore } from "zustand/vanilla";
import { PISTOL } from "../settings";
import { play, SOUND } from "../core/sound";
import { NO_INK } from "../core/toon";
import { camera, motion, playerCollider } from "../player/player";
import { Target, targets } from "../world/targets";
import { buildPistol } from "./pistol-model";

export type Hud = { ammo: number; red: boolean; reloading: boolean; hit: number; kill: number; bloom: number };
export const hud = createStore<Hud>(() => ({ ammo: PISTOL.magazine, red: false, reloading: false, hit: 0, kill: 0, bloom: 0 }));

const gun = buildPistol();
const rig = new Group(); rig.name = "WPN_View";
rig.add(gun.root); camera.add(rig);
const HIP = new Vector3(0.128, -0.126, -0.365), AIM = new Vector3(0, -0.0455, -0.27);
const magHome = gun.magazine.position.clone(), handHome = gun.leftHand.position.clone();

const flash = new Mesh(new BoxGeometry(0.035, 0.035, 0.16), new MeshBasicMaterial({ color: 0xd8fff6 }));
flash.position.copy(gun.muzzle.position).add(new Vector3(0, 0, -0.07)); flash.visible = false; flash.layers.set(NO_INK); gun.root.add(flash);
const flare = new Mesh(new BoxGeometry(0.15, 0.012, 0.012), new MeshBasicMaterial({ color: 0x5ff5e2 }));
flare.position.copy(gun.muzzle.position); flare.visible = false; flare.layers.set(NO_INK); gun.root.add(flare);
const glow = new PointLight(0x5ff5e2, 0, 7, 1.6); glow.position.copy(gun.muzzle.position); gun.root.add(glow);

function burst(size: number, from: Color, to: Color, speed: NumberRange, life: NumberRange): ParticleEmitter {
    const e = new ParticleEmitter();
    e.texture = assets.texture("assets/textures/particles/soft.png");
    e.enabled = false; e.shape = ParticleEmitterShape.Sphere; e.speed = speed; e.lifetime = life;
    e.size = new NumberSequence(size, 0); e.color = new ColorSequence(from, to); e.lightEmission = 1; e.acceleration = new Vector3(0, -6, 0);
    e.scale.setScalar(0.05); scene.add(e);
    return e;
}
const sparks = burst(0.05, new Color(0.8, 1, 0.95), new Color(0.1, 0.8, 0.7), new NumberRange(1.5, 5), new NumberRange(0.12, 0.35));
const chips = burst(0.06, new Color(1, 0.75, 0.4), new Color(0.6, 0.2, 0.05), new NumberRange(1, 4), new NumberRange(0.2, 0.5));

type Bolt = { mesh: Mesh; from: Vector3; to: Vector3; age: number; life: number };
const bolts: Bolt[] = [];
const boltMaterial = new MeshBasicMaterial({ color: 0x9ffff0 });
for (let i = 0; i < 8; i++) {
    const mesh = new Mesh(new BoxGeometry(0.022, 0.022, 0.9), boltMaterial);
    mesh.visible = false; mesh.layers.set(NO_INK); scene.add(mesh);
    bolts.push({ mesh, from: new Vector3(), to: new Vector3(), age: 1, life: 0 });
}
let nextBolt = 0;

let ammo = PISTOL.magazine, cooldown = 0, reload = -1, swayX = 0, swayY = 0, back = 0, backSpeed = 0, slide = 0, pull = 0, near = 0, bloom = 0, flashTime = 0, stage = 0;
const forward = new Vector3(), aim = new Vector3(), to = new Vector3(), eye = new Vector3(), end = new Vector3(), muzzle = new Vector3(), rotation = new Quaternion();
const FLAGS = QueryFilterFlags.EXCLUDE_SENSORS;

/** The live target closest to the middle of the view, inside the aim-help cone and not behind anything. */
function underReticle(): Target | undefined {
    let best: Target | undefined = undefined, angle = PISTOL.assistAngle;
    for (const t of targets) {
        if (!t.alive) continue;
        to.copy(t.center).sub(eye);
        const distance = to.length();
        if (distance > PISTOL.assistRange) continue;
        to.divideScalar(distance);
        const off = Math.max(0, Math.acos(MathUtils.clamp(to.dot(forward), -1, 1)) - 0.30 / distance);
        if (off >= angle) continue;
        const hit = world.castRay(new Ray(eye, to), distance + 0.2, true, FLAGS, undefined, playerCollider);
        if (hit === undefined || hit.collider.handle !== t.collider.handle) continue;
        best = t; angle = off;
    }
    return best;
}
function fire(target: Target | undefined): void {
    ammo -= 1; cooldown = PISTOL.fireInterval;
    aim.copy(forward);
    if (target !== undefined) {                                   // magnetism: bend a little toward the target
        to.copy(target.center).sub(eye).normalize();
        const off = aim.angleTo(to);
        if (off > 0.0001) aim.lerp(to, Math.min(1, PISTOL.magnetism / off) * 0.85).normalize();
    }
    const spread = (PISTOL.spread + bloom * 0.012) * (1 - motion.zoom * 0.7);
    aim.x += (Math.random() - 0.5) * spread; aim.y += (Math.random() - 0.5) * spread; aim.z += (Math.random() - 0.5) * spread; aim.normalize();
    const hit = world.castRay(new Ray(eye, aim), PISTOL.range, true, FLAGS, undefined, playerCollider);
    end.copy(eye).addScaledVector(aim, hit === undefined ? PISTOL.range : hit.timeOfImpact);
    gun.muzzle.getWorldPosition(muzzle);
    const bolt = bolts[nextBolt]; nextBolt = (nextBolt + 1) % bolts.length;
    bolt.from.copy(muzzle); bolt.to.copy(end); bolt.age = 0; bolt.life = Math.max(0.03, muzzle.distanceTo(end) / 95); bolt.mesh.visible = true;
    if (hit !== undefined) {
        to.copy(end).addScaledVector(aim, -0.04);
        sparks.position.copy(to); sparks.emit(14); chips.position.copy(to); chips.emit(8);
        for (const t of targets) {
            if (t.collider.handle !== hit.collider.handle) continue;
            const down = t.hit(PISTOL.damage);
            hud.setState((s: Hud) => ({ hit: s.hit + 1, kill: down ? s.kill + 1 : s.kill }));
        }
    }
    backSpeed += 1.05; slide = 1; pull = 1; bloom = Math.min(1, bloom + 0.34); flashTime = 0.045;
    motion.kick += 0.016 * (1 - motion.zoom * 0.35);
    flash.rotation.z = Math.random() * 3; flash.scale.setScalar(0.8 + Math.random() * 0.5);
    play(SOUND.fire, 0.75, 0.95 + Math.random() * 0.1);
}
const ease = (a: number, b: number, t: number): number => { const x = MathUtils.clamp((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };

/** Reload in clear steps: magazine leaves, a new one comes up in the hand, seats, slide racks. */
function poseReload(t: number): void {
    const drop = ease(0.10, 0.30, t), bring = ease(0.38, 0.62, t), away = ease(0.10, 0.26, t) * (1 - bring), seat = ease(0.62, 0.70, t);
    gun.leftHand.position.set(handHome.x - away * 0.10, handHome.y - away * 0.24 - (1 - seat) * bring * 0.045, handHome.z + away * 0.05);
    if (t < 0.34) { gun.magazine.visible = drop < 0.98; gun.magazine.position.set(magHome.x, magHome.y - drop * 0.30, magHome.z + drop * 0.07); }
    else { gun.magazine.visible = t > 0.40; gun.magazine.position.set(magHome.x - (1 - bring) * 0.09, magHome.y - (1 - bring) * 0.24 - (1 - seat) * bring * 0.045, magHome.z + (1 - bring) * 0.06); }
    if (stage === 0 && t > 0.10) { stage = 1; play(SOUND.magOut, 0.8); }
    if (stage === 1 && t > 0.64) { stage = 2; play(SOUND.magIn, 0.9); backSpeed -= 0.35; }
    if (stage === 2 && t > 0.80) { stage = 3; play(SOUND.slide, 0.8); slide = 1; backSpeed += 0.3; }
}

export function updatePistol(dt: number): void {
    
    const pad = input.gamepads.length > 0 ? input.gamepads[0] : undefined;
    camera.getWorldPosition(eye); camera.getWorldDirection(forward);
    const target = underReticle();
    motion.aimFriction = MathUtils.damp(motion.aimFriction, target === undefined ? 1 : PISTOL.friction, 18, dt);
    const zooming = (input.pointer.locked && input.pointer.isDown(2)) || (pad !== undefined && pad.buttons[6].pressed);
    motion.zoom = MathUtils.damp(motion.zoom, zooming && reload < 0 ? 1 : 0, 16, dt);

    cooldown -= dt; bloom = Math.max(0, bloom - dt * 2.6);
    const trigger = (input.pointer.locked && input.pointer.justPressed(0)) || (pad !== undefined && pad.buttons[7].justPressed);
    if (trigger && cooldown <= 0 && reload < 0) {
        if (ammo > 0) fire(target); else { play(SOUND.empty, 0.8); pull = 1; startReload(); }
    }
    if (input.keyboard.justPressed("KeyR") || (pad !== undefined && pad.buttons[2].justPressed)) startReload();
    if (reload >= 0) {
        reload += dt / PISTOL.reloadTime;
        poseReload(reload);
        if (reload >= 1) { reload = -1; ammo = PISTOL.magazine; gun.magazine.visible = true; gun.magazine.position.copy(magHome); gun.leftHand.position.copy(handHome); }
    }
    const s = hud.getState(), red = target !== undefined;
    if (s.ammo !== ammo || s.red !== red || s.reloading !== reload >= 0 || Math.abs(s.bloom - bloom) > 0.02) hud.setState({ ammo, red, reloading: reload >= 0, bloom });
}
export function startReload(): void { if (reload < 0 && ammo < PISTOL.magazine) { reload = 0; stage = 0; } }

export function poseWeapon(dt: number): void {
    // springs
    backSpeed += (-back * 420 - backSpeed * 26) * dt; back += backSpeed * dt;
    slide = MathUtils.damp(slide, ammo === 0 && reload < 0 ? 0.9 : 0, 20, dt); pull = MathUtils.damp(pull, 0, 16, dt);
    swayX = MathUtils.damp(swayX, MathUtils.clamp(motion.turnX, -0.06, 0.06), 12, dt); swayY = MathUtils.damp(swayY, MathUtils.clamp(motion.turnY, -0.06, 0.06), 12, dt);
    const hit = world.castRay(new Ray(eye, forward), 0.75, true, FLAGS, undefined, playerCollider);   // draw the gun in near walls, so it never pokes through
    near = MathUtils.damp(near, hit === undefined ? 0 : 1 - hit.timeOfImpact / 0.75, 14, dt);

    const z = motion.zoom, walk = Math.min(1, motion.speed / 5) * (1 - z * 0.85) * (motion.grounded ? 1 : 0.2);
    rig.position.lerpVectors(HIP, AIM, z);
    rig.position.x += Math.cos(motion.stride) * 0.010 * walk - swayX * 0.35 * (1 - z * 0.7);
    rig.position.y += -Math.abs(Math.sin(motion.stride)) * 0.010 * walk + swayY * 0.30 * (1 - z * 0.7) - motion.landed * 0.018 - near * 0.10;
    rig.position.z += back * 0.55 + near * 0.20;
    const t = reload < 0 ? 0 : ease(0, 0.12, reload) * (1 - ease(0.84, 1, reload));
    rig.rotation.set(back * 2.6 + swayY * 0.9 + near * 0.75 + t * 0.30, swayX * 1.1 + (1 - z) * 0.025, -swayX * 1.4 - t * 0.42 + Math.cos(motion.stride) * 0.008 * walk);
    rig.position.y += t * 0.035; rig.position.x -= t * 0.030;
    gun.slide.position.z = slide * 0.030;
    gun.trigger.position.z = pull * 0.004;
    gun.hammer.rotation.x = slide * 0.10;

    flashTime -= dt;
    flash.visible = flashTime > 0; flare.visible = flashTime > 0; glow.intensity = flashTime > 0 ? 1.1 : 0;
    for (const b of bolts) {
        if (!b.mesh.visible) continue;
        b.age += dt;
        if (b.age >= b.life) { b.mesh.visible = false; continue; }
        b.mesh.position.lerpVectors(b.from, b.to, b.age / b.life); b.mesh.lookAt(b.to);
        b.mesh.scale.z = Math.min(1, b.mesh.position.distanceTo(b.to) / 0.9 + 0.1);
    }
}
export const weapon = gun;
export const testing = { fireNow(): void { camera.getWorldPosition(eye); camera.getWorldDirection(forward); fire(underReticle()); }, hide(on: boolean): void { rig.visible = !on; }, zoom(): void { motion.zoom = 1; }, setReload(t: number): void { reload = t; stage = 3; poseReload(t); } };
rotation.identity();
