package com.wingedsheep.engine.scenarios

import com.wingedsheep.engine.core.CastSpell
import com.wingedsheep.engine.state.components.stack.ChosenTarget
import com.wingedsheep.engine.support.ScenarioTestBase
import com.wingedsheep.sdk.core.Phase
import com.wingedsheep.sdk.core.Step
import io.kotest.matchers.nulls.shouldNotBeNull
import io.kotest.matchers.shouldBe
import io.kotest.matchers.shouldNotBe

class AdventureSpellFaceCostRegressionTest : ScenarioTestBase() {
    init {
        test("short Adventure cast preserves the complete game state") {
            val game = scenario()
                .withPlayers("Player1", "Player2")
                .withCardOnBattlefield(1, "Beluna Grandsquall", summoningSickness = false)
                .withCardInHand(1, "Threadbind Clique")
                .withCardOnBattlefield(2, "Grizzly Bears", tapped = true)
                .withLandsOnBattlefield(1, "Plains", 2)
                .withCardInLibrary(1, "Forest")
                .withCardInLibrary(2, "Forest")
                .withActivePlayer(1)
                .inPhase(Phase.PRECOMBAT_MAIN, Step.PRECOMBAT_MAIN)
                .build()
            val card = game.findCardsInHand(1, "Threadbind Clique").first()
            val bear = game.findPermanent("Grizzly Bears").shouldNotBeNull()
            val before = game.state
            val result = game.execute(CastSpell(game.player1Id, card, targets = listOf(ChosenTarget.Permanent(bear)), faceIndex = 0))
            result.error shouldNotBe null
            game.state shouldBe before
            game.isInHand(1, "Threadbind Clique") shouldBe true
        }

        test("full price Adventure cast resolves with Beluna present") {
            val game = scenario()
                .withPlayers("Player1", "Player2")
                .withCardOnBattlefield(1, "Beluna Grandsquall", summoningSickness = false)
                .withCardInHand(1, "Threadbind Clique")
                .withCardOnBattlefield(2, "Grizzly Bears", tapped = true)
                .withLandsOnBattlefield(1, "Plains", 3)
                .withCardInLibrary(1, "Forest")
                .withCardInLibrary(2, "Forest")
                .withActivePlayer(1)
                .inPhase(Phase.PRECOMBAT_MAIN, Step.PRECOMBAT_MAIN)
                .build()
            val card = game.findCardsInHand(1, "Threadbind Clique").first()
            val bear = game.findPermanent("Grizzly Bears").shouldNotBeNull()
            game.execute(CastSpell(game.player1Id, card, targets = listOf(ChosenTarget.Permanent(bear)), faceIndex = 0)).error shouldBe null
            game.resolveStack()
            game.isInGraveyard(2, "Grizzly Bears") shouldBe true
        }
    }
}
