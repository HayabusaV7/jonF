import { Group, Mesh, MeshToonMaterial, Vector3 } from "three";
import { scene } from "clay";
import { Collider, ColliderDesc, RigidBodyDesc, world } from "clay/physics";
import { CylinderGeometry, BoxGeometry } from "three";
import { pixels, toon } from "../core/toon";
import { IRON, WOOD_DARK } from "./surfaces";
import { play, SOUND } from "../core/sound";

const FACE = pixels(48, 48, (x, y) => {
    const r = Math.hypot(x - 23.5, y - 23.5);
    return r < 4 ? [255, 216, 120] : r < 10 ? [214, 58, 44] : r < 16 ? [238, 224, 196] : r < 22 ? [170, 44, 48] : [238, 224, 196];
});

/** A practice target on a post. It falls when beaten and stands back up. */
export class Target {
    readonly center = new Vector3();
    readonly collider: Collider;
    alive = true;
    private health = 100;
    private readonly arm = new Group();
    private readonly material: MeshToonMaterial;
    private fall = 0;
    private speed = 0;
    private flash = 0;
    private wait = 0;

    constructor(name: string, x: number, z: number, height: number) {
        const base = new Mesh(new BoxGeometry(0.5, 0.08, 0.5), IRON); base.position.set(x, 0.04, z); base.name = name + "_Base";
        const post = new Mesh(new BoxGeometry(0.09, height - 0.34, 0.09), WOOD_DARK); post.position.set(x, 0.08 + (height - 0.34) / 2, z); post.name = name + "_Post";
        this.material = toon(0xffffff, FACE);
        const board = new Mesh(new CylinderGeometry(0.34, 0.34, 0.07, 14), [WOOD_DARK, this.material, WOOD_DARK]);
        board.rotation.set(Math.PI / 2, 0, 0); board.position.y = 0.34; board.name = name + "_Board";
        this.arm.position.set(x, height - 0.26, z);
        this.arm.add(board);
        for (const m of [base, post, board]) { m.castShadow = true; m.receiveShadow = true; }
        scene.add(base, post, this.arm);
        this.center.set(x, height + 0.08, z);
        const body = world.createRigidBody(RigidBodyDesc.fixed().setTranslation(x, height + 0.08, z));
        this.collider = world.createCollider(ColliderDesc.cuboid(0.31, 0.31, 0.05), body);
        const stand = world.createRigidBody(RigidBodyDesc.fixed().setTranslation(x, height / 2, z));
        world.createCollider(ColliderDesc.cuboid(0.08, height / 2 - 0.3, 0.08), stand);
    }
    hit(damage: number): boolean {
        if (!this.alive) return false;
        this.health -= damage; this.flash = 1; this.speed -= 1.6;
        play(SOUND.wood, 0.7, 0.9 + Math.random() * 0.2);
        if (this.health > 0) return false;
        this.alive = false; this.wait = 2.4; this.collider.setEnabled(false); play(SOUND.down, 0.6);
        return true;
    }
    update(dt: number): void {
        const goal = this.alive ? 0 : -1.52;
        this.speed += ((goal - this.fall) * (this.alive ? 160 : 60) - this.speed * (this.alive ? 9 : 7)) * dt;
        this.fall = Math.max(-1.56, this.fall + this.speed * dt);
        this.arm.rotation.x = this.fall;
        this.flash = Math.max(0, this.flash - dt * 7);
        this.material.emissive.setRGB(this.flash, this.flash * 0.7, this.flash * 0.4);
        this.material.emissiveIntensity = 1;
        if (!this.alive) {
            this.wait -= dt;
            if (this.wait <= 0) { this.alive = true; this.health = 100; this.collider.setEnabled(true); }
        }
    }
}
export const targets = [new Target("SM_Target_01", 2.3, -5.0, 1.45), new Target("SM_Target_02", 3.9, -5.3, 1.75), new Target("SM_Target_03", 5.5, -4.8, 1.25)];
export function update(dt: number): void { for (const t of targets) t.update(dt); }
