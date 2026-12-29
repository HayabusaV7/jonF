import { BoxGeometry, BufferGeometry, CylinderGeometry, Euler, Group, Material, Mesh, Quaternion, Vector3 } from "three";
import { scene } from "clay";
import { Collider, ColliderDesc, RigidBodyDesc, world } from "clay/physics";

export const level = new Group();
level.name = "L_Guild_Tavern";
scene.add(level);

/** Repeat a texture by real size, so painted pixels stay the same size on every object. */
function sizeUv(geometry: BufferGeometry, faces: number[][]): void {
    const uv = geometry.getAttribute("uv");
    if (uv === undefined) return;
    for (let f = 0; f < faces.length; f++) {
        for (let i = 0; i < 4; i++) {
            const k = f * 4 + i;
            uv.setXY(k, uv.getX(k) * faces[f][0], uv.getY(k) * faces[f][1]);
        }
    }
}
export type Place = { x: number; y: number; z: number; ry?: number; rx?: number; rz?: number; solid?: boolean };

/** A labeled block. y is its underside, so things sit on what is below them. */
export function block(name: string, w: number, h: number, d: number, material: Material, place: Place): Mesh {
    const geometry = new BoxGeometry(w, h, d);
    sizeUv(geometry, [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]]);
    const mesh = new Mesh(geometry, material);
    mesh.name = name;
    mesh.position.set(place.x, place.y + h / 2, place.z);
    mesh.rotation.set(place.rx ?? 0, place.ry ?? 0, place.rz ?? 0);
    mesh.castShadow = true; mesh.receiveShadow = true;
    level.add(mesh);
    if (place.solid !== false) solid(ColliderDesc.cuboid(w / 2, h / 2, d / 2), mesh);
    return mesh;
}
export function round(name: string, top: number, bottom: number, h: number, sides: number, material: Material, place: Place): Mesh {
    const mesh = new Mesh(new CylinderGeometry(top, bottom, h, sides), material);
    mesh.name = name;
    mesh.position.set(place.x, place.y + h / 2, place.z);
    mesh.rotation.set(place.rx ?? 0, place.ry ?? 0, place.rz ?? 0);
    mesh.castShadow = true; mesh.receiveShadow = true;
    level.add(mesh);
    if (place.solid !== false) solid(ColliderDesc.cylinder(h / 2, Math.max(top, bottom)), mesh);
    return mesh;
}
const q = new Quaternion();
export function solid(shape: ColliderDesc, mesh: Mesh): Collider {
    q.setFromEuler(new Euler(mesh.rotation.x, mesh.rotation.y, mesh.rotation.z));
    const p = mesh.position;
    const body = world.createRigidBody(RigidBodyDesc.fixed().setTranslation(p.x, p.y, p.z).setRotation({ x: q.x, y: q.y, z: q.z, w: q.w }));
    return world.createCollider(shape, body);
}
export const ZERO = new Vector3();
