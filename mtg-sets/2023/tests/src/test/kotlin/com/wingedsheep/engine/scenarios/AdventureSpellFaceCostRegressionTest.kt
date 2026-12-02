package com.wingedsheep.engine.scenarios

import com.wingedsheep.engine.core.CastSpell
import com.wingedsheep.engine.state.components.stack.ChosenTarget
import com.wingedsheep.engine.state.components.identity.PlayWithoutPayingCostComponent
import com.wingedsheep.engine.state.components.identity.PlayWithFixedAlternativeManaCostComponent
import com.wingedsheep.engine.support.ScenarioTestBase
import com.wingedsheep.engine.support.GameTestDriver
import com.wingedsheep.engine.support.TestCards
import com.wingedsheep.sdk.core.Color
import com.wingedsheep.sdk.core.ManaCost
import com.wingedsheep.sdk.model.Deck
import com.wingedsheep.sdk.dsl.card
import com.wingedsheep.sdk.dsl.Effects
import com.wingedsheep.sdk.scripting.MayCastWithoutPayingManaCost
import com.wingedsheep.sdk.scripting.GameObjectFilter
import com.wingedsheep.sdk.scripting.AdditionalCostPayment
import com.wingedsheep.sdk.scripting.ModifySpellCost
import com.wingedsheep.sdk.scripting.SpellCostTarget
import com.wingedsheep.sdk.scripting.CostModification
import com.wingedsheep.sdk.scripting.predicates.CardPredicate
import com.wingedsheep.sdk.core.Phase
import com.wingedsheep.sdk.core.Step
import io.kotest.matchers.nulls.shouldNotBeNull
import io.kotest.matchers.shouldBe
import io.kotest.matchers.shouldNotBe

class AdventureSpellFaceCostRegressionTest : ScenarioTestBase() {
    init {
        cardRegistry.register(card("Test Power Cost Reduction") {
            manaCost = "{0}"
            typeLine = "Artifact"
            staticAbility {
                ability = ModifySpellCost(
                    SpellCostTarget.YouCast(GameObjectFilter(cardPredicates = listOf(CardPredicate.PowerAtLeast(1)))),
                    CostModification.ReduceGeneric(1),
                )
            }
        })
        cardRegistry.register(card("Test Adventure Free Cast Permission") {
            manaCost = "{0}"
            typeLine = "Enchantment"
            staticAbility { ability = MayCastWithoutPayingManaCost(controllerOnly = true) }
        })
        cardRegistry.register(card("Test Instant Sorcery Free Cast Permission") {
            manaCost = "{0}"
            typeLine = "Enchantment"
            staticAbility {
                ability = MayCastWithoutPayingManaCost(
                    controllerOnly = true,
                    spellFilter = GameObjectFilter.InstantOrSorcery,
                )
            }
        })
        cardRegistry.register(card("Test Once Per Turn Instant Free Cast Permission") {
            manaCost = "{0}"
            typeLine = "Enchantment"
            staticAbility {
                ability = MayCastWithoutPayingManaCost(
                    controllerOnly = true,
                    spellFilter = GameObjectFilter.InstantOrSorcery,
                    oncePerTurn = true,
                )
            }
        })
        cardRegistry.register(card("Test Creature Only Free Cast Permission") {
            manaCost = "{0}"
            typeLine = "Enchantment"
            staticAbility {
                ability = MayCastWithoutPayingManaCost(
                    controllerOnly = true,
                    spellFilter = GameObjectFilter.Creature,
                )
            }
        })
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

        test("power based reduction does not match a noncreature Adventure face") {
            val game = scenario()
                .withPlayers("Player1", "Player2")
                .withCardOnBattlefield(1, "Test Power Cost Reduction")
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
            game.execute(CastSpell(game.player1Id, card, targets = listOf(ChosenTarget.Permanent(bear)), faceIndex = 0)).error shouldNotBe null
            game.state shouldBe before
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

        test("instant reduction makes the Adventure affordable in enumeration and execution") {
            val game = scenario()
                .withPlayers("Player1", "Player2")
                .withCardOnBattlefield(1, "Haughty Djinn", summoningSickness = false)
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
            game.getLegalActions(1).any {
                val cast = it.action as? CastSpell
                cast?.cardId == card && cast.faceIndex == 0 && it.isAffordable
            } shouldBe true
            game.execute(CastSpell(game.player1Id, card, targets = listOf(ChosenTarget.Permanent(bear)), faceIndex = 0)).error shouldBe null
            game.resolveStack()
            game.isInGraveyard(2, "Grizzly Bears") shouldBe true
        }

        test("graveyard Adventure permission uses the sorcery face for reduction") {
            val driver = GameTestDriver()
            driver.registerCards(TestCards.all)
            driver.initMirrorMatch(Deck.of("Forest" to 40), skipMulligans = true, startingPlayer = 0)
            driver.passPriorityUntil(Step.PRECOMBAT_MAIN)
            val you = driver.player1
            driver.putCreatureOnBattlefield(you, "Haughty Djinn")
            val knight = driver.putCreatureOnBattlefield(you, "Mosswood Dreadknight")
            val bolt = driver.putCardInHand(you, "Lightning Bolt")
            driver.giveMana(you, Color.RED, 1)
            driver.castSpell(you, bolt, listOf(knight)).isSuccess shouldBe true
            driver.bothPass()
            driver.bothPass()
            driver.giveMana(you, Color.BLACK, 1)
            val casts = driver.legalActions(you).filter {
                it.sourceZone == "GRAVEYARD" && (it.action as? CastSpell)?.cardId == knight
            }
            casts.size shouldBe 1
            casts.single().affordable shouldBe true
            driver.submit(CastSpell(playerId = you, cardId = knight, faceIndex = 0)).isSuccess shouldBe true
            driver.bothPass()
            driver.getExileCardNames(you).contains("Mosswood Dreadknight") shouldBe true
        }

        test("free graveyard Adventure enumeration includes a noncreature tax") {
            val driver = GameTestDriver()
            driver.registerCards(TestCards.all)
            driver.initMirrorMatch(Deck.of("Forest" to 40), skipMulligans = true, startingPlayer = 0)
            driver.passPriorityUntil(Step.PRECOMBAT_MAIN)
            val you = driver.player1
            driver.putPermanentOnBattlefield(you, "Thorn of Amethyst")
            val knight = driver.putCreatureOnBattlefield(you, "Mosswood Dreadknight")
            val bolt = driver.putCardInHand(you, "Lightning Bolt")
            driver.giveMana(you, Color.RED, 1)
            driver.giveColorlessMana(you, 1)
            driver.castSpell(you, bolt, listOf(knight)).isSuccess shouldBe true
            driver.bothPass()
            driver.bothPass()
            driver.addComponent(knight, PlayWithoutPayingCostComponent(you))
            driver.legalActions(you).any {
                it.sourceZone == "GRAVEYARD" && (it.action as? CastSpell)?.cardId == knight && it.affordable
            } shouldBe false
            val before = driver.state
            driver.submit(CastSpell(playerId = you, cardId = knight, faceIndex = 0)).isSuccess shouldBe false
            driver.state shouldBe before
            driver.giveColorlessMana(you, 1)
            driver.legalActions(you).any {
                it.sourceZone == "GRAVEYARD" && (it.action as? CastSpell)?.cardId == knight && it.affordable
            } shouldBe true
            driver.submit(CastSpell(playerId = you, cardId = knight, faceIndex = 0)).isSuccess shouldBe true
        }

        test("graveyard Adventure fixed alternative cost includes a noncreature tax") {
            val driver = GameTestDriver()
            driver.registerCards(TestCards.all)
            driver.initMirrorMatch(Deck.of("Forest" to 40), skipMulligans = true, startingPlayer = 0)
            driver.passPriorityUntil(Step.PRECOMBAT_MAIN)
            val you = driver.player1
            driver.putPermanentOnBattlefield(you, "Thorn of Amethyst")
            val knight = driver.putCreatureOnBattlefield(you, "Mosswood Dreadknight")
            val bolt = driver.putCardInHand(you, "Lightning Bolt")
            driver.giveMana(you, Color.RED, 1)
            driver.giveColorlessMana(you, 1)
            driver.castSpell(you, bolt, listOf(knight)).isSuccess shouldBe true
            driver.bothPass()
            driver.bothPass()
            driver.addComponent(knight, PlayWithFixedAlternativeManaCostComponent(you, ManaCost.ZERO))
            driver.legalActions(you).any {
                it.sourceZone == "GRAVEYARD" && (it.action as? CastSpell)?.cardId == knight && it.affordable
            } shouldBe false
            val before = driver.state
            driver.submit(CastSpell(playerId = you, cardId = knight, faceIndex = 0)).isSuccess shouldBe false
            driver.state shouldBe before
            driver.giveColorlessMana(you, 1)
            driver.legalActions(you).any {
                it.sourceZone == "GRAVEYARD" && (it.action as? CastSpell)?.cardId == knight && it.affordable
            } shouldBe true
            driver.submit(CastSpell(playerId = you, cardId = knight, faceIndex = 0)).isSuccess shouldBe true
        }

        test("Beluna discounts the creature face cast after its Adventure") {
            val driver = GameTestDriver()
            driver.registerCards(TestCards.all)
            driver.initMirrorMatch(Deck.of("Forest" to 40), skipMulligans = true, startingPlayer = 0)
            driver.passPriorityUntil(Step.PRECOMBAT_MAIN)
            val you = driver.player1
            driver.putCreatureOnBattlefield(you, "Beluna Grandsquall")
            val knight = driver.putCardInHand(you, "Mosswood Dreadknight")
            driver.giveMana(you, Color.BLACK, 1)
            driver.giveColorlessMana(you, 1)
            driver.submit(CastSpell(playerId = you, cardId = knight, faceIndex = 0)).isSuccess shouldBe true
            driver.bothPass()
            driver.getExileCardNames(you).contains("Mosswood Dreadknight") shouldBe true
            driver.giveMana(you, Color.GREEN, 1)
            driver.submit(CastSpell(playerId = you, cardId = knight)).isSuccess shouldBe true
            driver.bothPass()
            driver.assertPermanentExists(you, "Mosswood Dreadknight")
        }

        test("a noncreature tax sees the Adventure face and preserves rejection state") {
            fun gameWithPlains(count: Int) = scenario()
                .withPlayers("Player1", "Player2")
                .withCardOnBattlefield(1, "Thorn of Amethyst")
                .withCardInHand(1, "Threadbind Clique")
                .withCardOnBattlefield(2, "Grizzly Bears", tapped = true)
                .withLandsOnBattlefield(1, "Plains", count)
                .withCardInLibrary(1, "Forest")
                .withCardInLibrary(2, "Forest")
                .withActivePlayer(1)
                .inPhase(Phase.PRECOMBAT_MAIN, Step.PRECOMBAT_MAIN)
                .build()
            val short = gameWithPlains(3)
            val shortCard = short.findCardsInHand(1, "Threadbind Clique").first()
            val shortBear = short.findPermanent("Grizzly Bears").shouldNotBeNull()
            val before = short.state
            short.execute(CastSpell(short.player1Id, shortCard, targets = listOf(ChosenTarget.Permanent(shortBear)), faceIndex = 0)).error shouldNotBe null
            short.state shouldBe before
            val full = gameWithPlains(4)
            val fullCard = full.findCardsInHand(1, "Threadbind Clique").first()
            val fullBear = full.findPermanent("Grizzly Bears").shouldNotBeNull()
            full.execute(CastSpell(full.player1Id, fullCard, targets = listOf(ChosenTarget.Permanent(fullBear)), faceIndex = 0)).error shouldBe null
            full.resolveStack()
            full.isInGraveyard(2, "Grizzly Bears") shouldBe true
        }

        test("free Adventure cast still pays the chosen-face noncreature tax") {
            val game = scenario()
                .withPlayers("Player1", "Player2")
                .withCardOnBattlefield(1, "Test Adventure Free Cast Permission")
                .withCardOnBattlefield(1, "Thorn of Amethyst")
                .withCardInHand(1, "Threadbind Clique")
                .withCardOnBattlefield(2, "Grizzly Bears", tapped = true)
                .withLandsOnBattlefield(1, "Plains", 1)
                .withCardInLibrary(1, "Forest")
                .withCardInLibrary(2, "Forest")
                .withActivePlayer(1)
                .inPhase(Phase.PRECOMBAT_MAIN, Step.PRECOMBAT_MAIN)
                .build()
            val card = game.findCardsInHand(1, "Threadbind Clique").first()
            val bear = game.findPermanent("Grizzly Bears").shouldNotBeNull()
            game.getLegalActions(1).any {
                val cast = it.action as? CastSpell
                cast?.cardId == card && cast.faceIndex == 0 && cast.useWithoutPayingManaCost && it.isAffordable
            } shouldBe true
            game.execute(CastSpell(game.player1Id, card, targets = listOf(ChosenTarget.Permanent(bear)), faceIndex = 0, useWithoutPayingManaCost = true)).error shouldBe null
            game.resolveStack()
            game.isInGraveyard(2, "Grizzly Bears") shouldBe true
        }

        test("free Adventure cast cannot bypass a mandatory face cost") {
            val game = scenario()
                .withPlayers("Player1", "Player2")
                .withCardOnBattlefield(1, "Test Adventure Free Cast Permission")
                .withCardInHand(1, "My Precious")
                .withCardInLibrary(1, "Forest")
                .withCardInLibrary(2, "Forest")
                .withActivePlayer(1)
                .inPhase(Phase.PRECOMBAT_MAIN, Step.PRECOMBAT_MAIN)
                .build()
            val card = game.findCardsInHand(1, "My Precious").first()
            val before = game.state
            game.getLegalActions(1).any {
                val cast = it.action as? CastSpell
                cast?.cardId == card && cast.faceIndex == 0 && cast.useWithoutPayingManaCost && it.isAffordable
            } shouldBe false
            game.execute(CastSpell(game.player1Id, card, faceIndex = 0, useWithoutPayingManaCost = true)).error shouldNotBe null
            game.state shouldBe before
        }

        test("paid Adventure enumeration requires and offers the selected face sacrifice") {
            fun gameWithCreature(creature: Boolean): TestGame {
                val builder = scenario()
                    .withPlayers("Player1", "Player2")
                    .withCardInHand(1, "My Precious")
                    .withLandsOnBattlefield(1, "Swamp", 2)
                    .withCardInLibrary(1, "Forest")
                    .withCardInLibrary(2, "Forest")
                    .withActivePlayer(1)
                    .inPhase(Phase.PRECOMBAT_MAIN, Step.PRECOMBAT_MAIN)
                if (creature) builder.withCardOnBattlefield(1, "Grizzly Bears")
                return builder.build()
            }
            val without = gameWithCreature(false)
            val noCard = without.findCardsInHand(1, "My Precious").first()
            without.getLegalActions(1).any {
                val cast = it.action as? CastSpell
                cast?.cardId == noCard && cast.faceIndex == 0 && !cast.useWithoutPayingManaCost && it.isAffordable
            } shouldBe false
            val with = gameWithCreature(true)
            val card = with.findCardsInHand(1, "My Precious").first()
            val offered = with.getLegalActions(1).firstOrNull {
                val cast = it.action as? CastSpell
                cast?.cardId == card && cast.faceIndex == 0 && !cast.useWithoutPayingManaCost && it.isAffordable
            }.shouldNotBeNull()
            offered.additionalCostInfo.shouldNotBeNull()
        }

        test("free Adventure cast pays its selected face sacrifice") {
            val game = scenario()
                .withPlayers("Player1", "Player2")
                .withCardOnBattlefield(1, "Test Adventure Free Cast Permission")
                .withCardOnBattlefield(1, "Grizzly Bears")
                .withCardInHand(1, "My Precious")
                .withCardInLibrary(1, "Forest")
                .withCardInLibrary(1, "Forest")
                .withCardInLibrary(1, "Forest")
                .withCardInLibrary(2, "Forest")
                .withActivePlayer(1)
                .inPhase(Phase.PRECOMBAT_MAIN, Step.PRECOMBAT_MAIN)
                .build()
            val card = game.findCardsInHand(1, "My Precious").first()
            val bear = game.findPermanent("Grizzly Bears").shouldNotBeNull()
            val offered = game.getLegalActions(1).firstOrNull {
                val cast = it.action as? CastSpell
                cast?.cardId == card && cast.faceIndex == 0 && cast.useWithoutPayingManaCost && it.isAffordable
            }.shouldNotBeNull()
            offered.additionalCostInfo.shouldNotBeNull()
            val action = CastSpell(
                game.player1Id, card, faceIndex = 0, useWithoutPayingManaCost = true,
                additionalCostPayment = AdditionalCostPayment(sacrificedPermanents = listOf(bear)),
            )
            game.execute(action).error shouldBe null
            game.isOnBattlefield("Grizzly Bears") shouldBe false
            game.isInGraveyard(1, "Grizzly Bears") shouldBe true
            game.resolveStack()
            game.isInExile(1, "My Precious") shouldBe true
        }

        test("instant filtered free cast permission sees the Adventure face") {
            val game = scenario()
                .withPlayers("Player1", "Player2")
                .withCardOnBattlefield(1, "Test Instant Sorcery Free Cast Permission")
                .withCardOnBattlefield(1, "Thorn of Amethyst")
                .withCardInHand(1, "Threadbind Clique")
                .withCardOnBattlefield(2, "Grizzly Bears", tapped = true)
                .withLandsOnBattlefield(1, "Plains", 1)
                .withCardInLibrary(1, "Forest")
                .withCardInLibrary(2, "Forest")
                .withActivePlayer(1)
                .inPhase(Phase.PRECOMBAT_MAIN, Step.PRECOMBAT_MAIN)
                .build()
            val card = game.findCardsInHand(1, "Threadbind Clique").first()
            val bear = game.findPermanent("Grizzly Bears").shouldNotBeNull()
            game.getLegalActions(1).any {
                val cast = it.action as? CastSpell
                cast?.cardId == card && cast.faceIndex == 0 && cast.useWithoutPayingManaCost && it.isAffordable
            } shouldBe true
            game.execute(CastSpell(game.player1Id, card, targets = listOf(ChosenTarget.Permanent(bear)), faceIndex = 0, useWithoutPayingManaCost = true)).error shouldBe null
            game.resolveStack()
            game.isInGraveyard(2, "Grizzly Bears") shouldBe true
        }

        test("creature filtered free permission does not authorize the Adventure") {
            val game = scenario()
                .withPlayers("Player1", "Player2")
                .withCardOnBattlefield(1, "Test Creature Only Free Cast Permission")
                .withCardInHand(1, "Threadbind Clique")
                .withCardOnBattlefield(2, "Grizzly Bears", tapped = true)
                .withCardInLibrary(1, "Forest")
                .withCardInLibrary(2, "Forest")
                .withActivePlayer(1)
                .inPhase(Phase.PRECOMBAT_MAIN, Step.PRECOMBAT_MAIN)
                .build()
            val card = game.findCardsInHand(1, "Threadbind Clique").first()
            val bear = game.findPermanent("Grizzly Bears").shouldNotBeNull()
            game.getLegalActions(1).none {
                val cast = it.action as? CastSpell
                cast?.cardId == card && cast.faceIndex == 0 && cast.useWithoutPayingManaCost && it.isAffordable
            } shouldBe true
            val before = game.state
            game.execute(CastSpell(game.player1Id, card, targets = listOf(ChosenTarget.Permanent(bear)), faceIndex = 0, useWithoutPayingManaCost = true)).error shouldNotBe null
            game.state shouldBe before
        }

        test("once per turn face-filtered free permission is consumed") {
            val game = scenario()
                .withPlayers("Player1", "Player2")
                .withCardOnBattlefield(1, "Test Once Per Turn Instant Free Cast Permission")
                .withCardInHand(1, "Threadbind Clique")
                .withCardInHand(1, "Threadbind Clique")
                .withCardOnBattlefield(2, "Grizzly Bears", tapped = true)
                .withCardOnBattlefield(2, "Hill Giant", tapped = true)
                .withCardInLibrary(1, "Forest")
                .withCardInLibrary(2, "Forest")
                .withActivePlayer(1)
                .inPhase(Phase.PRECOMBAT_MAIN, Step.PRECOMBAT_MAIN)
                .build()
            val first = game.findCardsInHand(1, "Threadbind Clique").first()
            val bear = game.findPermanent("Grizzly Bears").shouldNotBeNull()
            game.execute(CastSpell(game.player1Id, first, targets = listOf(ChosenTarget.Permanent(bear)), faceIndex = 0, useWithoutPayingManaCost = true)).error shouldBe null
            game.resolveStack()
            val second = game.findCardsInHand(1, "Threadbind Clique").first()
            val giant = game.findPermanent("Hill Giant").shouldNotBeNull()
            val before = game.state
            game.execute(CastSpell(game.player1Id, second, targets = listOf(ChosenTarget.Permanent(giant)), faceIndex = 0, useWithoutPayingManaCost = true)).error shouldNotBe null
            game.state shouldBe before
        }

        test("instant filtered free-cast rider is consumed by an Adventure") {
            val ritual = card("Test Adventure Free Rider") {
                manaCost = "{G}"
                typeLine = "Sorcery"
                spell { effect = Effects.GrantNextSpellFreeCast(GameObjectFilter.InstantOrSorcery) }
            }
            val driver = GameTestDriver()
            driver.registerCards(TestCards.all + listOf(ritual))
            driver.initMirrorMatch(Deck.of("Forest" to 40), skipMulligans = true, startingPlayer = 0)
            driver.passPriorityUntil(Step.PRECOMBAT_MAIN)
            val you = driver.player1
            driver.giveMana(you, Color.GREEN, 1)
            val ritualId = driver.putCardInHand(you, "Test Adventure Free Rider")
            driver.castSpell(you, ritualId).isSuccess shouldBe true
            driver.bothPass()
            driver.state.pendingFreeCastSpells.size shouldBe 1
            val bear = driver.putCreatureOnBattlefield(driver.player2, "Grizzly Bears")
            driver.tapPermanent(bear)
            val card = driver.putCardInHand(you, "Threadbind Clique")
            driver.submit(CastSpell(you, card, targets = listOf(ChosenTarget.Permanent(bear)), faceIndex = 0, useWithoutPayingManaCost = true)).isSuccess shouldBe true
            driver.state.pendingFreeCastSpells.size shouldBe 0
        }
    }
}
