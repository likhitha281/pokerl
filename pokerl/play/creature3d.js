import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

export class Creature3D {
  constructor(scene, options = {}) {
    this.scene = scene;
    this.name = options.name || "Creature";
    this.side = options.side || "player";

    this.group = new THREE.Group();
    this.scene.add(this.group);

    this.model = null;
    this.mixer = null;
    this.currentAction = null;
    this.animations = new Map();

    this.basePosition = new THREE.Vector3();
    this.ready = false;

    this.loader = new GLTFLoader();
  }

  async load(url, options = {}) {
    const {
      scale = 1,
      position = [0, 0, 0],
      rotationY = 0
    } = options;

    console.log(`[PokéRL] Loading ${this.name}: ${url}`);

    const gltf = await this.loader.loadAsync(url);

    this.model = gltf.scene;

    this.model.scale.setScalar(scale);
    this.model.rotation.y = rotationY;

    this.model.traverse(object => {
      if (object.isMesh) {
        object.castShadow = true;
        object.receiveShadow = true;

        if (object.material) {
          object.material.needsUpdate = true;
        }
      }
    });

    /*
     * Normalize the model so wildly different source scales
     * still fit inside our arena.
     */
    const initialBox = new THREE.Box3().setFromObject(this.model);
    const initialSize = new THREE.Vector3();
    initialBox.getSize(initialSize);

    const maxDimension = Math.max(
      initialSize.x,
      initialSize.y,
      initialSize.z
    );

    if (maxDimension > 0) {
      const desiredHeight = 2.8;
      const normalization = desiredHeight / maxDimension;

      this.model.scale.multiplyScalar(normalization);
    }

    /*
     * Move model so its feet sit on y = 0 and its geometry
     * is horizontally centered.
     */
    const box = new THREE.Box3().setFromObject(this.model);
    const center = new THREE.Vector3();

    box.getCenter(center);

    this.model.position.x -= center.x;
    this.model.position.z -= center.z;
    this.model.position.y -= box.min.y;

    this.group.add(this.model);

    this.group.position.set(...position);
    this.basePosition.copy(this.group.position);

    if (gltf.animations && gltf.animations.length) {
      this.mixer = new THREE.AnimationMixer(this.model);

      for (const clip of gltf.animations) {
        const key = clip.name.toLowerCase();

        this.animations.set(
          key,
          this.mixer.clipAction(clip)
        );
      }
    }

    this.ready = true;

    console.log(
      `[PokéRL] Loaded ${this.name}. Animations:`,
      [...this.animations.keys()]
    );

    this.playIdle();

    return this;
  }

  findAnimation(names) {
    for (const requested of names) {
      const match = [...this.animations.keys()]
        .find(name => name.includes(requested));

      if (match) {
        return this.animations.get(match);
      }
    }

    return null;
  }

  play(
    action,
    {
      loop = THREE.LoopRepeat,
      repetitions = Infinity,
      fade = 0.18
    } = {}
  ) {
    if (!this.mixer) {
      return false;
    }

    const candidates = {
      idle: [
        "idle",
        "stand",
        "breath"
      ],

      attack: [
        "attack",
        "bite",
        "strike",
        "punch",
        "cast"
      ],

      hit: [
        "hit",
        "hurt",
        "damage",
        "impact"
      ],

      faint: [
        "death",
        "die",
        "faint",
        "knockout"
      ]
    };

    const next = this.findAnimation(
      candidates[action] || [action]
    );

    if (!next) {
      return false;
    }

    if (this.currentAction) {
      this.currentAction.fadeOut(fade);
    }

    next.reset();
    next.enabled = true;
    next.setLoop(loop, repetitions);
    next.fadeIn(fade);
    next.play();

    this.currentAction = next;

    return true;
  }

  playIdle() {
    return this.play("idle");
  }

  playAttack() {
    return this.play("attack", {
      loop: THREE.LoopOnce,
      repetitions: 1
    });
  }

  playHit() {
    return this.play("hit", {
      loop: THREE.LoopOnce,
      repetitions: 1
    });
  }

  playFaint() {
    return this.play("faint", {
      loop: THREE.LoopOnce,
      repetitions: 1
    });
  }

  face(target) {
    if (!target?.group) {
      return;
    }

    const targetPosition = new THREE.Vector3();
    const ownPosition = new THREE.Vector3();

    target.group.getWorldPosition(targetPosition);
    this.group.getWorldPosition(ownPosition);

    targetPosition.y = ownPosition.y;

    this.group.lookAt(targetPosition);
  }

  update(delta, elapsed) {
    if (this.mixer) {
      this.mixer.update(delta);
    }

    /*
     * Fallback breathing animation if the GLTF does not
     * contain skeletal animations.
     */
    if (!this.mixer || this.animations.size === 0) {
      this.group.position.y =
        this.basePosition.y +
        Math.sin(
          elapsed * 2 +
          (this.side === "player" ? 0 : 1)
        ) * 0.025;
    }
  }

  dispose() {
    this.mixer?.stopAllAction();

    this.group.traverse(object => {
      if (!object.isMesh) {
        return;
      }

      object.geometry?.dispose();

      if (Array.isArray(object.material)) {
        object.material.forEach(
          material => material.dispose()
        );
      } else {
        object.material?.dispose();
      }
    });

    this.scene.remove(this.group);
  }
}