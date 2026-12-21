import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.181.1/build/three.module.js";

export class Battle3D {
  constructor(container) {
    this.container = container;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x0b1210);
    this.scene.fog = new THREE.Fog(0x0b1210, 15, 38);

    this.clock = new THREE.Clock();

    this.camera = new THREE.PerspectiveCamera(
      42,
      container.clientWidth / container.clientHeight,
      0.1,
      100
    );

    this.camera.position.set(10, 8, 14);
    this.camera.lookAt(0, 1, 0);

    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: false
    });

    this.renderer.setPixelRatio(
      Math.min(window.devicePixelRatio, 2)
    );

    this.renderer.setSize(
      container.clientWidth,
      container.clientHeight
    );

    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    this.renderer.outputColorSpace = THREE.SRGBColorSpace;

    container.appendChild(this.renderer.domElement);

    this.buildEnvironment();
    this.buildLights();
    this.buildFighters();

    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(container);

    this.animate = this.animate.bind(this);
    this.frame = requestAnimationFrame(this.animate);
  }

  buildEnvironment() {
    const floor = new THREE.Mesh(
      new THREE.CircleGeometry(11, 64),
      new THREE.MeshStandardMaterial({
        color: 0x344d3b,
        roughness: 0.92,
        metalness: 0.02
      })
    );

    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;

    this.scene.add(floor);

    const ring = new THREE.Mesh(
      new THREE.RingGeometry(5.7, 5.82, 64),
      new THREE.MeshStandardMaterial({
        color: 0xe2c46c,
        roughness: 0.65
      })
    );

    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.015;

    this.scene.add(ring);

    const innerRing = new THREE.Mesh(
      new THREE.RingGeometry(2.0, 2.06, 64),
      new THREE.MeshStandardMaterial({
        color: 0x8fa896,
        roughness: 0.8
      })
    );

    innerRing.rotation.x = -Math.PI / 2;
    innerRing.position.y = 0.02;

    this.scene.add(innerRing);

    const ground = new THREE.Mesh(
      new THREE.PlaneGeometry(80, 80),
      new THREE.MeshStandardMaterial({
        color: 0x111815,
        roughness: 1
      })
    );

    ground.rotation.x = -Math.PI / 2;
    ground.position.y = -0.05;
    ground.receiveShadow = true;

    this.scene.add(ground);

    this.addArenaPillars();
  }

  addArenaPillars() {
    const geometry = new THREE.CylinderGeometry(
      0.16,
      0.22,
      2.5,
      12
    );

    const material = new THREE.MeshStandardMaterial({
      color: 0x526158,
      roughness: 0.75
    });

    const positions = [
      [-7, -4],
      [7, -4],
      [-7, 4],
      [7, 4]
    ];

    positions.forEach(([x, z]) => {
      const pillar = new THREE.Mesh(geometry, material);

      pillar.position.set(x, 1.25, z);
      pillar.castShadow = true;
      pillar.receiveShadow = true;

      this.scene.add(pillar);

      const light = new THREE.PointLight(
        0xffc96b,
        8,
        6,
        2
      );

      light.position.set(x, 2.7, z);

      this.scene.add(light);
    });
  }

  buildLights() {
    const hemi = new THREE.HemisphereLight(
      0xbdd7ff,
      0x263125,
      1.8
    );

    this.scene.add(hemi);

    const key = new THREE.DirectionalLight(
      0xffffff,
      4
    );

    key.position.set(-4, 10, 5);
    key.castShadow = true;

    key.shadow.mapSize.width = 2048;
    key.shadow.mapSize.height = 2048;

    key.shadow.camera.left = -12;
    key.shadow.camera.right = 12;
    key.shadow.camera.top = 12;
    key.shadow.camera.bottom = -12;

    this.scene.add(key);

    const rim = new THREE.DirectionalLight(
      0x77aaff,
      2
    );

    rim.position.set(8, 5, -7);

    this.scene.add(rim);
  }

  createFighter(color) {
    const group = new THREE.Group();

    const body = new THREE.Mesh(
      new THREE.SphereGeometry(1, 32, 32),
      new THREE.MeshStandardMaterial({
        color,
        roughness: 0.55,
        metalness: 0.05
      })
    );

    body.scale.set(1, 1.15, 0.9);
    body.position.y = 1.1;

    body.castShadow = true;
    body.receiveShadow = true;

    group.add(body);

    const head = new THREE.Mesh(
      new THREE.SphereGeometry(0.62, 32, 32),
      new THREE.MeshStandardMaterial({
        color,
        roughness: 0.5
      })
    );

    head.position.set(0, 2.15, 0);
    head.castShadow = true;

    group.add(head);

    const eyeMaterial = new THREE.MeshBasicMaterial({
      color: 0xffffff
    });

    const pupilMaterial = new THREE.MeshBasicMaterial({
      color: 0x101010
    });

    [-0.23, 0.23].forEach(x => {
      const eye = new THREE.Mesh(
        new THREE.SphereGeometry(0.11, 16, 16),
        eyeMaterial
      );

      eye.position.set(x, 2.24, 0.56);
      group.add(eye);

      const pupil = new THREE.Mesh(
        new THREE.SphereGeometry(0.055, 16, 16),
        pupilMaterial
      );

      pupil.position.set(x, 2.24, 0.65);
      group.add(pupil);
    });

    return group;
  }

  buildFighters() {
    this.player = this.createFighter(0xe7652d);
    this.opponent = this.createFighter(0x397bd4);

    this.player.position.set(-3.4, 0, 2.3);
    this.player.rotation.y = Math.PI * 0.2;

    this.opponent.position.set(3.4, 0, -2.3);
    this.opponent.rotation.y = -Math.PI * 0.8;

    this.scene.add(this.player);
    this.scene.add(this.opponent);
  }

  resize() {
    const width = this.container.clientWidth;
    const height = this.container.clientHeight;

    if (!width || !height) return;

    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();

    this.renderer.setSize(width, height, false);
  }

  animate() {
    this.frame = requestAnimationFrame(this.animate);

    const t = this.clock.getElapsedTime();

    if (this.player) {
      this.player.position.y =
        Math.sin(t * 2.2) * 0.06;
    }

    if (this.opponent) {
      this.opponent.position.y =
        Math.sin(t * 2.0 + 1) * 0.06;
    }

    this.camera.position.x =
      10 + Math.sin(t * 0.12) * 0.45;

    this.camera.lookAt(0, 1, 0);

    this.renderer.render(
      this.scene,
      this.camera
    );
  }

  destroy() {
    cancelAnimationFrame(this.frame);

    this.resizeObserver.disconnect();

    this.renderer.dispose();

    this.container.replaceChildren();
  }
}