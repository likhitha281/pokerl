export class BattleDirector {
  constructor(options = {}) {
    this.battle3d = options.battle3d;

    this.renderState =
      options.renderState;

    this.showMessage =
      options.showMessage;

    this.running = false;
  }

  wait(ms) {
    return new Promise(resolve => {
      setTimeout(resolve, ms);
    });
  }

  /*
   * Extract useful information from PokéRL's textual
   * battle events without changing the Python engine.
   *
   * Example:
   *
   * "Pyron used Ember Dash: 18 damage. It's super effective."
   */
  parseEvents(events = []) {
    return events.map(text => {
      const lower =
        text.toLowerCase();

      let damage = null;

      const damageMatch =
        text.match(
          /(\d+)\s+damage/i
        );

      if(damageMatch) {
        damage =
          Number(
            damageMatch[1]
          );
      }

      return {
        text,
        damage,

        missed:
          lower.includes(
            "missed"
          ),

        superEffective:
          lower.includes(
            "super effective"
          ),

        resisted:
          lower.includes(
            "not very effective"
          ),

        poisoned:
          lower.includes(
            "poison"
          ),

        recovered:
          lower.includes(
            "recover"
          )
      };
    });
  }

  /*
   * Find which events belong to the player and which
   * belong to the opponent.
   */
  splitEvents(
    previousState,
    nextState
  ) {
    const parsed =
      this.parseEvents(
        nextState.events || []
      );

    const playerName =
      previousState.you.name;

    const opponentName =
      previousState.opp.name;

    const player = [];
    const opponent = [];
    const other = [];

    for(const event of parsed) {
      if(
        event.text.startsWith(
          playerName + " "
        )
      ) {
        player.push(event);

      } else if(
        event.text.startsWith(
          opponentName + " "
        )
      ) {
        opponent.push(event);

      } else {
        other.push(event);
      }
    }

    return {
      player,
      opponent,
      other
    };
  }

  effectivenessText(event) {
    if(event.superEffective) {
      return "SUPER EFFECTIVE!";
    }

    if(event.resisted) {
      return "NOT VERY EFFECTIVE";
    }

    if(event.missed) {
      return "MISSED!";
    }

    return null;
  }

  async showEvents(events) {
    for(const event of events) {
      this.showMessage(
        event.text
      );

      await this.wait(450);

      const effectiveness =
        this.effectivenessText(
          event
        );

      if(effectiveness) {
        this.showMessage(
          effectiveness
        );

        await this.wait(450);
      }
    }
  }

  /*
   * Main turn sequence.
   *
   * previousState:
   * state currently visible to the user
   *
   * nextState:
   * state returned by Python after the turn has been
   * completely resolved
   */
  async playTurn({
    previousState,
    nextState,
    move
  }) {
    if(this.running) {
      return;
    }

    this.running = true;

    try {
      const groups =
        this.splitEvents(
          previousState,
          nextState
        );

      /*
       * ------------------------------------------
       * PLAYER TURN
       * ------------------------------------------
       */

      this.showMessage(
        `${previousState.you.name} used ${move.name}!`
      );

      await this.battle3d
        .playPlayerAttack(
          move.type
        );

      /*
       * Now reveal the resulting HP/status changes.
       *
       * This makes the HUD update happen AFTER the
       * visual impact instead of before it.
       */
      this.renderState(
        nextState,
        {
          preserveEvents:true
        }
      );

      await this.showEvents(
        groups.player
      );

      /*
       * ------------------------------------------
       * OPPONENT TURN
       * ------------------------------------------
       *
       * We don't have a real opponent model yet.
       * For now we use the opponent placeholder
       * attack animation.
       */

      if(
        groups.opponent.length &&
        !nextState.done
      ) {
        await this.wait(250);

        await this.battle3d
          .playOpponentAttack();

        await this.showEvents(
          groups.opponent
        );
      }

      /*
       * Miscellaneous events such as poison ticks,
       * recovery or end-of-turn status.
       */
      if(groups.other.length) {
        await this.showEvents(
          groups.other
        );
      }

      /*
       * Final authoritative render.
       */
      this.renderState(
        nextState
      );

    } finally {
      this.running = false;
    }
  }
}