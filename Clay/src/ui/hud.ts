import "./hud.css";
import { PISTOL } from "../settings";
import { Hud, hud } from "../weapons/pistol";

function make(parent: HTMLElement, name: string): HTMLElement { const e = document.createElement("div"); e.className = name; parent.appendChild(e); return e; }
const root = make(document.body, "hud");
const reticle = make(root, "reticle");
make(reticle, "tick dot");
const bars: HTMLElement[] = [], marks: HTMLElement[] = [], pips: HTMLElement[] = [];
for (let i = 0; i < 4; i++) { bars.push(make(reticle, "tick bar")); marks.push(make(root, "mark")); }
const ammo = make(root, "ammo"), row = make(ammo, "pips"), count = make(ammo, "count");
for (let i = 0; i < PISTOL.magazine; i++) pips.push(make(row, "pip"));
let hitTime = 0, killTime = 0, lastHit = 0, lastKill = 0;

function show(s: Hud): void {
    reticle.className = s.red ? "reticle red" : "reticle";
    const gap = 13 + s.bloom * 12;
    for (let i = 0; i < 4; i++) bars[i].style.transform = `rotate(${i * 90}deg) translate(0px, ${-gap}px)`;
    count.textContent = s.reloading ? "··" : `${s.ammo}`;
    for (let i = 0; i < pips.length; i++) pips[i].className = i < s.ammo ? "pip" : "pip spent";
    if (s.hit !== lastHit) { lastHit = s.hit; hitTime = 0.22; }
    if (s.kill !== lastKill) { lastKill = s.kill; killTime = 0.35; }
}
show(hud.getState());
hud.subscribe(show);
export function update(dt: number): void {
    hitTime = Math.max(0, hitTime - dt); killTime = Math.max(0, killTime - dt);
    const a = Math.max(hitTime / 0.22, killTime / 0.35);
    for (let i = 0; i < 4; i++) {
        marks[i].style.opacity = `${a}`; marks[i].style.backgroundColor = killTime > 0 ? "#ff4a3a" : "#ffffff";
        marks[i].style.transform = `rotate(${45 + i * 90}deg) translate(0px, ${-(12 + (1 - a) * 5)}px)`;
    }
}
