// Every number you might want to tune lives here.
export const GRAVITY = -22;
export const WALK_SPEED = 5.2;
export const SPRINT_SPEED = 7.8;
export const JUMP_HEIGHT = 1.25;
export const EYE_HEIGHT = 0.72;          // above the middle of the player capsule
export const MOUSE_SENSITIVITY = 0.0021;
export const FOV = 72;
export const SLOW_MOTION = 0.25;

// Pistol. Starting values to tune by feel.
export const PISTOL = {
    damage: 34,
    magazine: 12,
    fireInterval: 0.17,
    reloadTime: 1.45,
    spread: 0.0035,                      // radians
    range: 60,
    zoomFov: 40,
    // Aim help, only while the reticle is red
    assistAngle: 0.050,                  // reticle turns red inside this angle, in radians
    assistRange: 32,
    friction: 0.45,                      // look speed is multiplied by this over a target
    magnetism: 0.040,                    // the most a shot may bend toward a target, in radians
};
