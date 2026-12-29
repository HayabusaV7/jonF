import { Group, Mesh, MeshToonMaterial, Object3D, Vector2, Vector3 } from "three";
import * as s from "clay/modeling";
import { toon } from "../core/toon";

// Sizes are millimetres. Y points forward, Z up, X right.
const SHELL = toon(0xe9edf4), DARK = toon(0x2f3445), GLOW = toon(0x35f0dc, null, 1.6), ACCENT = toon(0xff6a2b), STEEL = toon(0x8f9db3);
const GLOVE = toon(0x5a3626), SKIN = toon(0xe0a27e), SLEEVE = toon(0x7a2a2f), CUFF = toon(0xd9a441);

function paint(part: s.Part, material: MeshToonMaterial): s.Part {
    part.mesh.traverse((object: Object3D): void => {
        if (object instanceof Mesh) { object.material = material; object.castShadow = false; object.receiveShadow = false; object.frustumCulled = false; }
    });
    return part;
}
/** Extrude a side view. Points are [forward, up]. */
function side(name: string, points: number[][], width: number, x = 0): s.Part {
    const outline = points.map((p) => new Vector2(p[0], p[1]));
    const part = s.extrude(name, outline, width);
    s.at(part, { rx: 90, rz: 90 });
    return s.transform(part, { x: x - width / 2 });
}
function finger(name: string, points: number[][], from: number, to: number): s.Part {
    const path = new s.Path(points.map((p) => new Vector3(p[0], p[1], p[2])));
    return s.wire(name, s.filletPath(path, 7), { diameters: [[0, from], [0.7, (from + to) / 2], [1, to]], tip: "round" });
}

export type PistolModel = {
    root: Group; slide: Group; trigger: Group; hammer: Group; magazine: Group; muzzle: Object3D; eject: Object3D;
    rightHand: Group; leftHand: Group;
};
function holder(name: string, ...parts: s.Part[]): Group {
    const g = new Group(); g.name = name;
    for (const p of parts) g.add(p.mesh);
    return g;
}

export function buildPistol(): PistolModel {
    // Frame, with the trigger opening cut out
    const frame = side("SK_Pistol_Frame", [[-46, 4], [122, 4], [131, -2], [120, -11], [64, -13], [60, -31], [50, -39], [24, -39], [15, -31], [11, -16], [2, -22], [-13, -92], [-54, -88], [-42, -16], [-56, -4]], 22);
    s.cut(frame, side("trigger_gap", [[23, -15], [55, -15], [51, -31], [26, -31]], 60));
    s.chamfer(frame, 2.4);
    paint(frame, DARK);
    const panelR = paint(s.chamfer(side("SK_Pistol_Grip_Panel_R", [[-8, -26], [-19, -80], [-46, -77], [-37, -24]], 3, 12), 1), STEEL);
    const panelL = paint(s.chamfer(side("SK_Pistol_Grip_Panel_L", [[-8, -26], [-19, -80], [-46, -77], [-37, -24]], 3, -12), 1), STEEL);
    const rail = paint(side("SK_Pistol_Rail_Light", [[66, -9], [116, -7], [112, -4], [66, -5]], 23), GLOW);

    // Slide: one long clean wedge
    const slide = side("SK_Pistol_Slide", [[-58, 6], [-65, 20], [-54, 37], [10, 42], [92, 39], [148, 29], [157, 19], [150, 6]], 28);
    s.chamfer(slide, 2.6);
    for (let i = 0; i < 4; i++) {
        for (const x of [-15, 15]) s.cut(slide, side("grip_cut_" + i, [[-46 + i * 9, 12], [-42 + i * 9, 12], [-38 + i * 9, 34], [-42 + i * 9, 34]], 5, x));
    }
    s.cut(slide, side("port", [[24, 30], [64, 30], [58, 60], [30, 60]], 17, 6));
    paint(slide, SHELL);
    const stripR = paint(side("SK_Pistol_Slide_Light_R", [[-2, 19], [118, 17], [124, 20], [-2, 23]], 2.4, 13.6), GLOW);
    const stripL = paint(side("SK_Pistol_Slide_Light_L", [[-2, 19], [118, 17], [124, 20], [-2, 23]], 2.4, -13.6), GLOW);
    const tail = paint(side("SK_Pistol_Slide_Accent", [[70, 25], [104, 24], [98, 30], [74, 32]], 28.8), ACCENT);
    const front = paint(side("SK_Pistol_Sight_Front", [[120, 32], [132, 30], [130, 41], [124, 41]], 4), ACCENT);
    const rear = side("SK_Pistol_Sight_Rear", [[-48, 37], [-34, 39], [-36, 48], [-46, 47]], 18);
    s.cut(rear, side("notch", [[-60, 42], [-20, 42], [-20, 60], [-60, 60]], 6));
    paint(rear, DARK);

    const barrel = s.tube("SK_Pistol_Barrel", 15, 8, 150);
    s.at(barrel, { rx: -90 }); s.transform(barrel, { y: 14, z: 20 });
    paint(barrel, STEEL);
    const ring = s.tube("SK_Pistol_Barrel_Ring", 19, 13, 6);
    s.at(ring, { rx: -90 }); s.transform(ring, { y: 157, z: 20 });
    paint(ring, GLOW);

    const trigger = paint(s.chamfer(side("SK_Pistol_Trigger", [[33, -13], [41, -13], [39, -21], [42, -29], [36, -29], [32, -21]], 7), 1), ACCENT);
    const hammer = paint(s.chamfer(side("SK_Pistol_Hammer", [[-58, 8], [-74, 26], [-68, 33], [-54, 18]], 8), 1), ACCENT);
    const cell = paint(s.chamfer(side("SK_Pistol_Magazine", [[-12, -18], [-27, -96], [-51, -93], [-37, -18]], 14), 1), STEEL);
    const base = paint(s.chamfer(side("SK_Pistol_Magazine_Base", [[-14, -92], [-15, -101], [-56, -97], [-54, -88]], 20), 2), DARK);
    const charge = paint(side("SK_Pistol_Magazine_Charge", [[-20, -30], [-31, -84], [-39, -83], [-29, -30]], 14.8), GLOW);

    // Hands: blocky on purpose, matching the art guide
    s.detail(7);
    const palmR = paint(s.hull("SK_Jon_Hand_R_Palm", [[16, -16, -20], [18, -58, -12], [6, -72, -16], [-6, -60, -14], [20, -20, -78], [18, -62, -80], [4, -78, -76], [-6, -64, -80], [14, -84, -48]].map((p) => new Vector3(p[0], p[1], p[2]))), GLOVE);
    const fingersR: s.Part[] = [];
    for (let i = 0; i < 3; i++) {
        const z = -46 - i * 16.5, y = 1 - i * 3.4;
        fingersR.push(paint(finger("SK_Jon_Hand_R_Finger_0" + (i + 2), [[20, y - 22, z], [18, y + 5, z], [2, y + 14, z], [-15, y + 6, z - 1], [-17, y - 10, z - 1]], 17, 13), i === 2 ? SKIN : GLOVE));
    }
    const index = paint(finger("SK_Jon_Hand_R_Finger_01", [[19, -24, -24], [18, 8, -23], [14, 30, -22], [3, 45, -23]], 16, 12), GLOVE);
    const thumbR = paint(finger("SK_Jon_Hand_R_Thumb", [[10, -64, -18], [-10, -62, -6], [-19, -40, 0], [-19, -8, 2]], 19, 14), GLOVE);
    const armR = paint(s.wire("SK_Jon_Forearm_R", new s.Path([new Vector3(9, -72, -48), new Vector3(24, -150, -76), new Vector3(66, -420, -190)]), { diameters: [[0, 46], [0.2, 52], [1, 86]], tip: "flat" }), SLEEVE);
    const cuffR = paint(s.wire("SK_Jon_Bracer_R", new s.Path([new Vector3(17, -118, -65), new Vector3(30, -182, -88)]), { diameters: [[0, 60], [1, 68]], tip: "flat" }), CUFF);
    const plateR = paint(s.wire("SK_Jon_Bracer_R_Plate", new s.Path([new Vector3(31, -190, -90), new Vector3(50, -300, -138)]), { diameters: [[0, 70], [0.5, 80], [1, 76]], tip: "flat" }), DARK);

    const palmL = paint(s.hull("SK_Jon_Hand_L_Palm", [[-20, -4, -34], [-34, -22, -30], [-38, -50, -38], [-22, -56, -40], [-18, 0, -88], [-36, -20, -96], [-40, -56, -92], [-22, -62, -94]].map((p) => new Vector3(p[0], p[1], p[2]))), GLOVE);
    const fingersL: s.Part[] = [];
    for (let i = 0; i < 4; i++) {
        const z = -42 - i * 15.5, y = 18 - i * 3.6;
        fingersL.push(paint(finger("SK_Jon_Hand_L_Finger_0" + (i + 1), [[-30, y - 24, z], [-23, y + 2, z], [-2, y + 13, z], [19, y + 6, z], [28, y - 10, z]], 17, 13), i > 1 ? SKIN : GLOVE));
    }
    const thumbL = paint(finger("SK_Jon_Hand_L_Thumb", [[-32, -34, -34], [-26, -14, -14], [-20, 14, -7], [-19, 36, -6]], 19, 13), GLOVE);
    const armL = paint(s.wire("SK_Jon_Forearm_L", new s.Path([new Vector3(-33, -50, -72), new Vector3(-66, -120, -110), new Vector3(-196, -390, -236)]), { diameters: [[0, 46], [0.2, 52], [1, 86]], tip: "flat" }), SLEEVE);
    const cuffL = paint(s.wire("SK_Jon_Bracer_L", new s.Path([new Vector3(-53, -92, -95), new Vector3(-84, -156, -126)]), { diameters: [[0, 60], [1, 68]], tip: "flat" }), CUFF);
    s.detail(0);

    const slideGroup = holder("Pistol_Slide_Group", slide, stripR, stripL, tail, front, rear);
    const magazine = holder("Pistol_Magazine_Group", cell, base, charge);
    const triggerGroup = holder("Pistol_Trigger_Group", trigger), hammerGroup = holder("Pistol_Hammer_Group", hammer);
    const rightHand = holder("Jon_Hand_R", palmR, ...fingersR, index, thumbR, armR, cuffR, plateR);
    const leftHand = holder("Jon_Hand_L", palmL, ...fingersL, thumbL, armL, cuffL);
    const root = new Group(); root.name = "WPN_Pistol";
    const body = holder("Pistol_Frame_Group", frame, panelR, panelL, rail, barrel, ring);
    const muzzle = new Object3D(); muzzle.name = "Muzzle"; muzzle.position.set(0, 0.020, -0.172);
    const eject = new Object3D(); eject.name = "ShellEject"; eject.position.set(0.014, 0.036, -0.044);
    root.add(body, slideGroup, triggerGroup, hammerGroup, magazine, rightHand, leftHand, muzzle, eject);
    return { root, slide: slideGroup, trigger: triggerGroup, hammer: hammerGroup, magazine, muzzle, eject, rightHand, leftHand };
}
