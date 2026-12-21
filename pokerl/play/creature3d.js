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

    this.animations = new Map();
    this.currentAction = null;

    this.ready = false;

    this.basePosition = new THREE.Vector3();

    this.loader = new GLTFLoader();
  }

  async load(url, options = {}) {
    const {
      scale = 1,
      position = [0, 0, 0],
      rotationY = 0
    } = options;

    const gltf = await this.loader.loadAsync(url);

    this.model = gltf.scene;

    this.model.scale.setScalar(scale);
    this.model.position.set(0, 0, 0);
    this.model.rotation.y = rotationY;

    this.model.traverse(object => {
      if (object.isMesh) {
        object.castShadow = true;
        object.receiveShadow = true;
      }
    });

    this.group.add(this.model);

    this.group.position.set(...position);
    this.basePosition.copy(this.group.position);

    if (gltf.animations?.length) {
      this.mixer = new THREE.AnimationMixer(this.model);

      for (const clip of gltf.animations) {
        this.animations.set(
          clip.name.toLowerCase(),
          this.mixer.clipAction(clip)
        );
      }
    }

    this.ready = true;

    console.log(
      `[PokéRL] Loaded ${this.name}`,
      {
        animations: [...this.animations.keys()]
      }
    );

    this.playIdle();

    return this;
  }

  findAnimation(names) {
    for (const requested of names) {
      const key = [...this.animations.keys()].find(name =>
        name.includes(requested)
      );

      if (key) {
        return this.animations.get(key);
      }
    }

    return null;
  }

  play(action, {
    loop = THREE.LoopRepeat,
    repetitions = Infinity,
    fade = 0.18
  } = {}) {
    if (!this.mixer) {
      return false;
    }

    const candidates = {
      idle: [
        "idle",
        "stand",
        "breathing"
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
        "damage",
        "hurt",
        "impact"
      ],

      faint: [
        "faint",
        "death",
        "die",
        "knockout"
      ]
    };

    const next = this.findAnimation(
      candidates[action] || [action]
    );

    if (!next) {
      return false;
    }

    if (this.currentAction === next) {
      return true;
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
    if (!target) {
      return;
    }

    const targetPosition = new THREE.Vector3();

    target.group.getWorldPosition(targetPosition);

    const ownPosition = new THREE.Vector3();

    this.group.getWorldPosition(ownPosition);

    targetPosition.y = ownPosition.y;

    this.group.lookAt(targetPosition);
  }

  update(delta, elapsed) {
    if (this.mixer) {
      this.mixer.update(delta);
    }

    if (!this.model) {
      return;
    }

    // Very subtle breathing movement even if the model
    // doesn't contain an idle animation.
    if (!this.mixer || !this.animations.size) {
      this.group.position.y =
        this.basePosition.y +
        Math.sin(
          elapsed * 2 +
          (this.side === "player" ? 0 : 1)
        ) * 0.025;
    }
  }

  setVisible(visible) {
    this.group.visible = visible;
  }

  dispose() {
    if (this.mixer) {
      this.mixer.stopAllAction();
    }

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