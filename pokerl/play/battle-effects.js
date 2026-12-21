import * as THREE from "three";

export class BattleEffects {
  constructor(scene) {
    this.scene = scene;
    this.active = [];
  }

  wait(ms) {
    return new Promise(resolve => {
      setTimeout(resolve, ms);
    });
  }

  async flash(position, color = 0xffffff) {
    const geometry =
      new THREE.SphereGeometry(
        0.25,
        16,
        16
      );

    const material =
      new THREE.MeshBasicMaterial({
        color,
        transparent:true,
        opacity:1
      });

    const flash =
      new THREE.Mesh(
        geometry,
        material
      );

    flash.position.copy(
      position
    );

    this.scene.add(
      flash
    );

    const start =
      performance.now();

    return new Promise(resolve => {
      const animate = now => {
        const progress =
          Math.min(
            1,
            (now - start) / 280
          );

        const scale =
          1 + progress * 4;

        flash.scale.setScalar(
          scale
        );

        material.opacity =
          1 - progress;

        if(progress < 1){
          requestAnimationFrame(
            animate
          );

          return;
        }

        this.scene.remove(
          flash
        );

        geometry.dispose();
        material.dispose();

        resolve();
      };

      requestAnimationFrame(
        animate
      );
    });
  }

  async projectile(
    from,
    to,
    {
      color = 0xff7a18,
      duration = 450,
      size = 0.24
    } = {}
  ) {
    const geometry =
      new THREE.SphereGeometry(
        size,
        18,
        18
      );

    const material =
      new THREE.MeshBasicMaterial({
        color
      });

    const projectile =
      new THREE.Mesh(
        geometry,
        material
      );

    projectile.position.copy(
      from
    );

    this.scene.add(
      projectile
    );

    const light =
      new THREE.PointLight(
        color,
        8,
        4
      );

    light.position.copy(
      projectile.position
    );

    this.scene.add(
      light
    );

    const start =
      performance.now();

    return new Promise(resolve => {
      const animate = now => {
        const progress =
          Math.min(
            1,
            (now - start) /
              duration
          );

        /*
         * Smooth interpolation.
         */
        projectile.position
          .lerpVectors(
            from,
            to,
            progress
          );

        /*
         * Small arc.
         */
        projectile.position.y +=
          Math.sin(
            progress *
            Math.PI
          ) * 1.2;

        light.position.copy(
          projectile.position
        );

        /*
         * Pulse.
         */
        const pulse =
          1 +
          Math.sin(
            progress *
            Math.PI *
            8
          ) * .18;

        projectile.scale.setScalar(
          pulse
        );

        if(progress < 1){
          requestAnimationFrame(
            animate
          );

          return;
        }

        this.scene.remove(
          projectile
        );

        this.scene.remove(
          light
        );

        geometry.dispose();
        material.dispose();

        resolve();
      };

      requestAnimationFrame(
        animate
      );
    });
  }

  async fireAttack(
    from,
    to
  ) {
    await this.projectile(
      from,
      to,
      {
        color:0xff5a18,
        duration:430,
        size:.28
      }
    );

    await this.flash(
      to,
      0xffb347
    );
  }

  async electricAttack(
    from,
    to
  ) {
    await this.projectile(
      from,
      to,
      {
        color:0xffe23b,
        duration:300,
        size:.2
      }
    );

    await this.flash(
      to,
      0xffffaa
    );
  }

  async waterAttack(
    from,
    to
  ) {
    await this.projectile(
      from,
      to,
      {
        color:0x4ba3ff,
        duration:400,
        size:.25
      }
    );

    await this.flash(
      to,
      0x8fd4ff
    );
  }

  async grassAttack(
    from,
    to
  ) {
    await this.projectile(
      from,
      to,
      {
        color:0x6fce5b,
        duration:420,
        size:.23
      }
    );

    await this.flash(
      to,
      0xa7ef83
    );
  }

  async genericAttack(
    from,
    to
  ) {
    await this.projectile(
      from,
      to,
      {
        color:0xffffff,
        duration:350,
        size:.22
      }
    );

    await this.flash(
      to,
      0xffffff
    );
  }

  async attackByType(
    type,
    from,
    to
  ) {
    switch(
      String(type)
        .toLowerCase()
    ){
      case "fire":
        return this.fireAttack(
          from,
          to
        );

      case "electric":
        return this.electricAttack(
          from,
          to
        );

      case "water":
        return this.waterAttack(
          from,
          to
        );

      case "grass":
        return this.grassAttack(
          from,
          to
        );

      default:
        return this.genericAttack(
          from,
          to
        );
    }
  }
}