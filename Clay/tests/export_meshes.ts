// Prints every solid mesh in the level so the slicing test can read it: clay test tests/export_meshes.ts
import "../main";
import type { Page } from "clay/test";
import { scene } from "clay";
import { InstancedMesh, Mesh, MeshToonMaterial, Object3D, SkinnedMesh, Vector3 } from "three";

export default async function test(page: Page): Promise<void> {
    await page.step(5);
    scene.updateMatrixWorld(true);
    let n = 0;
    scene.traverse((o: Object3D): void => {
        if (!(o instanceof Mesh) || o instanceof SkinnedMesh || o instanceof InstancedMesh) return;
        const g = o.geometry, p = g.getAttribute("position");
        if (!p || p.count > 60000) return;
        const v = new Vector3(), out: string[] = [], index: string[] = [];
        for (let i = 0; i < p.count; i++) {
            v.set(p.getX(i), p.getY(i), p.getZ(i)).applyMatrix4(o.matrixWorld);
            out.push(String(Math.round(v.x * 100000)), String(Math.round(v.y * 100000)), String(Math.round(v.z * 100000)));
        }
        const ix = g.index;
        if (ix) { for (let i = 0; i < ix.count; i++) index.push(String(ix.getX(i))); }
        else { for (let i = 0; i < p.count; i++) index.push(String(i)); }
        let chain = o.name === "" ? "-" : o.name;
        for (let q: Object3D | null = o.parent; q !== null && q !== scene; q = q.parent) chain = (q.name === "" ? "-" : q.name) + "/" + chain;
        const m = o.material;
        let color = "0.5,0.5,0.5";
        if (m instanceof MeshToonMaterial) color = String(m.color.r) + "," + String(m.color.g) + "," + String(m.color.b);
        const text = out.join(",") + "|" + index.join(","), size = 30000;
        for (let i = 0; i < text.length; i += size) console.log("@@MESH;" + String(n) + ";" + chain + ";" + color + ";" + text.slice(i, i + size));
        n++;
    });
    console.log("@@DONE;" + String(n));
}
