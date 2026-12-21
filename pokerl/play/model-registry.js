/* Creature model registry: map creature names to glTF models + placement.
   Add a dedicated model by adding an entry; battle logic never changes. */
export const FALLBACK_MODEL = {
  url: "./assets/models/cinderox.gltf",
  scale: 1,
  rotationY: 0,
  animationAliases: {}
};

export const CREATURE_MODELS = {
  Cinderox: { url: "./assets/models/cinderox.gltf", scale: 1, rotationY: 0 }
  // e.g. Aquava: { url: "./assets/models/aquava.gltf", scale: 1, rotationY: 0 }
};

/** Model config for a creature name, falling back to the shared model. */
export function modelFor(name) {
  return { ...FALLBACK_MODEL, ...(CREATURE_MODELS[name] || {}) };
}
