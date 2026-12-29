import { AnimationMixer, Bone, Object3D, Vector3 } from "three";
import { SpringBoneSimulator, assets, scene } from "clay";
import { ColliderDesc, RigidBodyDesc, world } from "clay/physics";
import { celShade, findClip } from "../core/toon";
import { camera } from "../player/player";

// Local-only files from the OpenGame Game Character Database. Free in our game, but never commit or share them.
const innkeeper = assets.gltf("assets/opengame/qorath-belm.glb");
const patron = assets.gltf("assets/opengame/kethra-vool.glb");
const fighter = assets.gltf("assets/opengame/lukas-brenner.glb");
const girl = assets.gltf("assets/characters/SK_Girl.glb");

function put(model: Object3D, name: string, x: number, z: number, ry: number, scale: number): void {
    model.name = name; model.position.set(x, 0, z); model.rotation.y = ry; model.scale.setScalar(scale); scene.add(model);
    const body = world.createRigidBody(RigidBodyDesc.fixed().setTranslation(x, 0.9, z));
    world.createCollider(ColliderDesc.capsule(0.6, 0.28), body);
}
celShade(innkeeper.scene, 1.15); celShade(patron.scene, 1.15); celShade(fighter.scene, 1.15); celShade(girl.scene);
put(innkeeper.scene, "NPC_Qorath", -3.9, -4.55, 0.10, 1.04);
put(patron.scene, "NPC_Kethra", 5.4, -0.6, -1.0, 1.06);
put(fighter.scene, "NPC_Lukas", -5.4, 0.9, 1.9, 1.02);
put(girl.scene, "NPC_Girl", -1.35, 1.0, 0.42, 0.955);
new AnimationMixer(innkeeper.scene).clipAction(findClip(innkeeper.animations, "breathing_idle")).play();
new AnimationMixer(patron.scene).clipAction(findClip(patron.animations, "look_around_idle")).play();
new AnimationMixer(fighter.scene).clipAction(findClip(fighter.animations, "standing_idle")).play();
new AnimationMixer(girl.scene).clipAction(findClip(fighter.animations, "breathing_idle")).play();

function bones(...names: string[]): Bone[] {
    const list: Bone[] = [];
    for (const n of names) { const b = girl.scene.getObjectByName(n); if (b instanceof Bone) list.push(b); else throw new Error("missing bone " + n); }
    return list;
}
// Soft body motion
const soft = [
    new SpringBoneSimulator(bones("Jiggle_Bust_L", "Jiggle_Bust_L_Tip"), { stiffness: 190, damping: 9, gravity: new Vector3(0, -1.5, 0), maxAngle: 0.35 }),
    new SpringBoneSimulator(bones("Jiggle_Bust_R", "Jiggle_Bust_R_Tip"), { stiffness: 190, damping: 9, gravity: new Vector3(0, -1.5, 0), maxAngle: 0.35 }),
    new SpringBoneSimulator(bones("Jiggle_Ponytail_1", "Jiggle_Ponytail_2", "Jiggle_Ponytail_3", "Jiggle_Ponytail_4", "Jiggle_Ponytail_5"), { stiffness: 60, damping: 6, gravity: new Vector3(0, -2, 0), maxAngle: 0.7 }),
];
// Eyes follow you
const eyes = [girl.scene.getObjectByName("SK_Girl_Eye_L_Iris"), girl.scene.getObjectByName("SK_Girl_Eye_R_Iris")];
export const cast = { girl: girl.scene, innkeeper: innkeeper.scene, patron: patron.scene, fighter: fighter.scene, eyes, watcher: camera };

export function lateUpdate(dt: number): void { for (const s of soft) s.update(dt); }
