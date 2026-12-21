import { modelFor } from "./model-registry.js";
import * as THREE from "three";

import {
  Creature3D
} from "./creature3d.js";

import {
  BattleEffects
} from "./battle-effects.js";


const PLAYER_MODEL = {
  url:
    "./assets/models/cinderox.gltf",

  scale:1,

  position:[
    -3.6,
    0,
    2.7
  ],

  rotationY:
    Math.PI / 2
};


export class Battle3D {

  constructor(container) {

    this.container =
      container;


    /* ======================================================
       SCENE
       ====================================================== */

    this.scene =
      new THREE.Scene();


    this.scene.background =
      new THREE.Color(
        0x07110e
      );


    this.scene.fog =
      new THREE.Fog(
        0x07110e,
        16,
        40
      );


    this.clock =
      new THREE.Clock();


    /* ======================================================
       STATE
       ====================================================== */

    this.playerCreature =
      null;

    this.opponentCreature =
      null;

    this.currentPlayerName =
      null;

    this.loadingPlayerName =
      null;

    this.animating =
      false;


    /* ======================================================
       CAMERA
       ====================================================== */

    this.camera =
      new THREE.PerspectiveCamera(
        42,

        container.clientWidth /
        Math.max(
          container.clientHeight,
          1
        ),

        .1,
        100
      );


    this.defaultCameraPosition =
      new THREE.Vector3(
        10,
        8,
        14
      );


    this.camera.position.copy(
      this.defaultCameraPosition
    );


    this.defaultCameraTarget =
      new THREE.Vector3(
        0,
        1,
        0
      );


    this.camera.lookAt(
      this.defaultCameraTarget
    );


    /* ======================================================
       RENDERER
       ====================================================== */

    this.renderer =
      new THREE.WebGLRenderer({
        antialias:true,
        alpha:false
      });


    this.renderer.setPixelRatio(
      Math.min(
        window.devicePixelRatio ||
        1,
        2
      )
    );


    this.renderer.setSize(
      container.clientWidth,
      container.clientHeight
    );


    this.renderer.shadowMap.enabled =
      true;


    this.renderer.shadowMap.type =
      THREE.PCFSoftShadowMap;


    this.renderer.outputColorSpace =
      THREE.SRGBColorSpace;


    this.renderer.toneMapping =
      THREE.ACESFilmicToneMapping;


    this.renderer.toneMappingExposure =
      1.15;


    container.appendChild(
      this.renderer.domElement
    );


    /* ======================================================
       WORLD
       ====================================================== */

    this.buildEnvironment();

    this.buildLights();

    this.buildFallbackFighters();


    this.effects =
      new BattleEffects(
        this.scene
      );


    /* ======================================================
       RESIZE
       ====================================================== */

    this.resizeObserver =
      new ResizeObserver(
        () => this.resize()
      );


    this.resizeObserver.observe(
      container
    );


    /* ======================================================
       LOOP
       ====================================================== */

    this.animate =
      this.animate.bind(this);


    this.frame =
      requestAnimationFrame(
        this.animate
      );
  }


  /* ==========================================================
     ENVIRONMENT
     ========================================================== */

  buildEnvironment() {

    const floor =
      new THREE.Mesh(

        new THREE.CircleGeometry(
          11,
          96
        ),

        new THREE.MeshStandardMaterial({
          color:0x344d3b,
          roughness:.92,
          metalness:.02
        })
      );


    floor.rotation.x =
      -Math.PI / 2;


    floor.receiveShadow =
      true;


    this.scene.add(
      floor
    );


    const outerRing =
      new THREE.Mesh(

        new THREE.RingGeometry(
          5.7,
          5.82,
          96
        ),

        new THREE.MeshStandardMaterial({
          color:0xe2c46c,
          roughness:.65
        })
      );


    outerRing.rotation.x =
      -Math.PI / 2;


    outerRing.position.y =
      .015;


    this.scene.add(
      outerRing
    );


    const centerRing =
      new THREE.Mesh(

        new THREE.RingGeometry(
          2,
          2.06,
          96
        ),

        new THREE.MeshStandardMaterial({
          color:0x8fa896,
          roughness:.8
        })
      );


    centerRing.rotation.x =
      -Math.PI / 2;


    centerRing.position.y =
      .02;


    this.scene.add(
      centerRing
    );


    const worldFloor =
      new THREE.Mesh(

        new THREE.PlaneGeometry(
          80,
          80
        ),

        new THREE.MeshStandardMaterial({
          color:0x101714,
          roughness:1
        })
      );


    worldFloor.rotation.x =
      -Math.PI / 2;


    worldFloor.position.y =
      -.05;


    worldFloor.receiveShadow =
      true;


    this.scene.add(
      worldFloor
    );


    this.addArenaPillars();
  }


  addArenaPillars() {

    const geometry =
      new THREE.CylinderGeometry(
        .16,
        .22,
        2.5,
        12
      );


    const material =
      new THREE.MeshStandardMaterial({
        color:0x526158,
        roughness:.75
      });


    const positions = [
      [-7,-4],
      [7,-4],
      [-7,4],
      [7,4]
    ];


    positions.forEach(
      ([x,z]) => {

        const pillar =
          new THREE.Mesh(
            geometry,
            material
          );


        pillar.position.set(
          x,
          1.25,
          z
        );


        pillar.castShadow =
          true;


        pillar.receiveShadow =
          true;


        this.scene.add(
          pillar
        );


        const light =
          new THREE.PointLight(
            0xffc96b,
            8,
            6,
            2
          );


        light.position.set(
          x,
          2.7,
          z
        );


        this.scene.add(
          light
        );
      }
    );
  }


  /* ==========================================================
     LIGHTS
     ========================================================== */

  buildLights() {

    const hemisphere =
      new THREE.HemisphereLight(
        0xbdd7ff,
        0x263125,
        1.8
      );


    this.scene.add(
      hemisphere
    );


    const key =
      new THREE.DirectionalLight(
        0xffffff,
        4
      );


    key.position.set(
      -4,
      10,
      5
    );


    key.castShadow =
      true;


    key.shadow.mapSize.width =
      2048;


    key.shadow.mapSize.height =
      2048;


    key.shadow.camera.left =
      -12;


    key.shadow.camera.right =
      12;


    key.shadow.camera.top =
      12;


    key.shadow.camera.bottom =
      -12;


    this.scene.add(
      key
    );


    const rim =
      new THREE.DirectionalLight(
        0x77aaff,
        2
      );


    rim.position.set(
      8,
      5,
      -7
    );


    this.scene.add(
      rim
    );
  }


  /* ==========================================================
     FALLBACK FIGHTERS
     ========================================================== */

  createFallbackFighter(color) {

    const group =
      new THREE.Group();


    const body =
      new THREE.Mesh(

        new THREE.SphereGeometry(
          1,
          32,
          32
        ),

        new THREE.MeshStandardMaterial({
          color,
          roughness:.55
        })
      );


    body.scale.set(
      1,
      1.15,
      .9
    );


    body.position.y =
      1.1;


    body.castShadow =
      true;


    group.add(
      body
    );


    const head =
      new THREE.Mesh(

        new THREE.SphereGeometry(
          .62,
          32,
          32
        ),

        new THREE.MeshStandardMaterial({
          color,
          roughness:.5
        })
      );


    head.position.set(
      0,
      2.15,
      0
    );


    head.castShadow =
      true;


    group.add(
      head
    );


    return group;
  }


  buildFallbackFighters() {

    this.player =
      this.createFallbackFighter(
        0xe7652d
      );


    this.player.position.set(
      -3.6,
      0,
      2.7
    );


    this.opponent =
      this.createFallbackFighter(
        0x397bd4
      );


    this.opponent.position.set(
      3.5,
      0,
      -2.5
    );


    this.scene.add(
      this.player
    );


    this.scene.add(
      this.opponent
    );
  }


  /* ==========================================================
     MODEL
     ========================================================== */

  /* Load the opponent as a real Creature3D (same pipeline as the player).
     The model is parented under the fallback group so existing attack/shake
     movement still applies; the procedural placeholder is hidden. */
  async setOpponentCreature(name) {
    if (!name || this.currentOpponentName === name || this.loadingOpponentName === name) return;
    this.loadingOpponentName = name;
    try {
      if (this.opponentCreature) { this.opponentCreature.dispose(); this.opponentCreature = null; }
      const cfg = modelFor(name);
      const creature = new Creature3D(this.scene, { name, side: "opponent" });
      await creature.load(cfg.url, { scale: cfg.scale, position: [0, 0, 0], rotationY: cfg.rotationY - Math.PI / 2 });
      if (creature.model) {
        this.opponent.children.forEach(c => { c.visible = false; });
        this.scene.remove(creature.model);
        this.opponent.add(creature.model);
        creature.model.position.set(0, 0, 0);
      }
      this.opponentCreature = creature;
      this.currentOpponentName = name;
    } catch (error) {
      console.error("[PokéRL] Opponent model failed; using placeholder", error);
      this.opponent.children.forEach(c => { c.visible = true; });
      this.currentOpponentName = null;
    } finally {
      this.loadingOpponentName = null;
    }
  }

  async setPlayerCreature(name) {

    if(!name) {
      return;
    }


    if(
      this.currentPlayerName ===
        name &&
      this.playerCreature
    ) {
      return;
    }


    if(
      this.loadingPlayerName ===
      name
    ) {
      return;
    }


    this.loadingPlayerName =
      name;


    this.player.visible =
      true;


    if(
      this.playerCreature
    ) {

      this.playerCreature
        .dispose();


      this.playerCreature =
        null;
    }


    try {

      const creature =
        new Creature3D(
          this.scene,
          {
            name,
            side:"player"
          }
        );


      await creature.load(
        modelFor(name).url,
        {
          scale:
            PLAYER_MODEL.scale,

          position:
            PLAYER_MODEL.position,

          rotationY:
            PLAYER_MODEL.rotationY
        }
      );


      this.playerCreature =
        creature;


      this.player.visible =
        false;


      this.currentPlayerName =
        name;


    } catch(error) {

      console.error(
        "[PokéRL] Player model failed",
        error
      );


      this.player.visible =
        true;


      this.currentPlayerName =
        null;


    } finally {

      this.loadingPlayerName =
        null;
    }
  }


  /* ==========================================================
     WORLD POSITIONS
     ========================================================== */

  getPlayerPosition() {

    const position =
      new THREE.Vector3();


    if(
      this.playerCreature
    ) {

      this.playerCreature
        .group
        .getWorldPosition(
          position
        );

    } else {

      this.player
        .getWorldPosition(
          position
        );
    }


    position.y +=
      1.4;


    return position;
  }


  getOpponentPosition() {

    const position =
      new THREE.Vector3();


    this.opponent
      .getWorldPosition(
        position
      );


    position.y +=
      1.5;


    return position;
  }


  /* ==========================================================
     CAMERA
     ========================================================== */

  moveCamera(
    destination,
    target,
    duration=400
  ) {

    const from =
      this.camera
        .position
        .clone();


    const start =
      performance.now();


    return new Promise(
      resolve => {

        const frame =
          now => {

            const raw =
              Math.min(
                1,
                (now-start) /
                duration
              );


            const p =
              raw *
              raw *
              (3-2*raw);


            this.camera
              .position
              .lerpVectors(
                from,
                destination,
                p
              );


            this.camera.lookAt(
              target
            );


            if(raw < 1) {

              requestAnimationFrame(
                frame
              );

            } else {

              resolve();
            }
          };


        requestAnimationFrame(
          frame
        );
      }
    );
  }


  async focusPlayer() {

    const target =
      this.getPlayerPosition();


    const camera =
      target
        .clone()
        .add(
          new THREE.Vector3(
            4.2,
            2.7,
            5
          )
        );


    await this.moveCamera(
      camera,
      target,
      330
    );
  }


  async focusOpponent() {

    const target =
      this.getOpponentPosition();


    const camera =
      target
        .clone()
        .add(
          new THREE.Vector3(
            -4.5,
            2.8,
            -4.5
          )
        );


    await this.moveCamera(
      camera,
      target,
      330
    );
  }


  async resetCamera() {

    await this.moveCamera(
      this.defaultCameraPosition,
      this.defaultCameraTarget,
      420
    );
  }


  /* ==========================================================
     HIT REACTIONS
     ========================================================== */

  shakeObject(
    object,
    duration=280
  ) {

    const original =
      object.position.clone();


    const start =
      performance.now();


    return new Promise(
      resolve => {

        const frame =
          now => {

            const p =
              Math.min(
                1,
                (now-start) /
                duration
              );


            const strength =
              (1-p) *
              .28;


            object.position.x =
              original.x +
              Math.sin(
                p *
                Math.PI *
                12
              ) *
              strength;


            if(p < 1) {

              requestAnimationFrame(
                frame
              );

            } else {

              object.position.copy(
                original
              );


              resolve();
            }
          };


        requestAnimationFrame(
          frame
        );
      }
    );
  }


  async shakeOpponent() {

    await this.shakeObject(
      this.opponent
    );
  }


  async shakePlayer() {

    const target =
      this.playerCreature
        ? this.playerCreature.group
        : this.player;


    await this.shakeObject(
      target
    );
  }


  /* ==========================================================
     PLAYER ATTACK
     ========================================================== */

  async playPlayerAttack(type) {

    this.animating =
      true;


    try {

      const from =
        this.getPlayerPosition();


      const to =
        this.getOpponentPosition();


      await this.focusPlayer();


      this.playerCreature
        ?.playAttack();


      await this.effects.wait(
        180
      );


      await this.effects
        .attackByType(
          type,
          from,
          to
        );


      await this.shakeOpponent();


      await this.effects.wait(
        100
      );


      await this.resetCamera();


    } finally {

      this.animating =
        false;
    }
  }


  /* ==========================================================
     OPPONENT ATTACK
     ========================================================== */

  async playOpponentAttack(
    type="Normal"
  ) {

    this.animating =
      true;


    try {

      const from =
        this.getOpponentPosition();


      const to =
        this.getPlayerPosition();


      await this.focusOpponent();


      /*
       * Placeholder lunges toward player.
       */
      const original =
        this.opponent
          .position
          .clone();


      const direction =
        to
          .clone()
          .sub(from)
          .normalize();


      this.opponent.position.add(
        direction.multiplyScalar(
          1
        )
      );


      await this.effects.wait(
        160
      );


      await this.effects
        .attackByType(
          type,
          from,
          to
        );


      this.opponent.position.copy(
        original
      );


      await this.shakePlayer();


      await this.effects.wait(
        100
      );


      await this.resetCamera();


    } finally {

      this.animating =
        false;
    }
  }


  /* ==========================================================
     RESIZE
     ========================================================== */

  resize() {

    const width =
      this.container.clientWidth;


    const height =
      this.container.clientHeight;


    if(
      !width ||
      !height
    ) {
      return;
    }


    this.camera.aspect =
      width /
      height;


    this.camera
      .updateProjectionMatrix();


    this.renderer.setSize(
      width,
      height,
      false
    );
  }


  /* ==========================================================
     LOOP
     ========================================================== */

  animate() {

    this.frame =
      requestAnimationFrame(
        this.animate
      );


    const delta =
      this.clock.getDelta();


    const t =
      this.clock.elapsedTime;


    if(
      this.player &&
      this.player.visible
    ) {

      this.player.position.y =
        Math.sin(
          t*2.2
        ) *
        .06;
    }


    if(
      this.opponent
    ) {

      this.opponent.position.y =
        Math.sin(
          t*2+1
        ) *
        .06;
    }


    this.playerCreature
      ?.update(
        delta,
        t
      );


    if(
      !this.animating
    ) {

      this.camera.position.x =
        10 +
        Math.sin(
          t*.12
        ) *
        .45;


      this.camera.lookAt(
        this.defaultCameraTarget
      );
    }


    this.renderer.render(
      this.scene,
      this.camera
    );
  }


  /* ==========================================================
     CLEANUP
     ========================================================== */

  destroy() {

    cancelAnimationFrame(
      this.frame
    );


    this.resizeObserver
      .disconnect();


    this.playerCreature
      ?.dispose();


    this.opponentCreature
      ?.dispose();


    this.renderer.dispose();


    this.container
      .replaceChildren();
  }
}