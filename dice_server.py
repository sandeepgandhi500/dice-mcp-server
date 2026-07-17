#!/usr/bin/env python3
"""
Simple Dice Roller MCP Server - Coin flips, dice notation, and D&D roll mechanics
"""
import sys
import re
import random
import logging
from mcp.server.fastmcp import FastMCP

# Configure logging to stderr
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)
logger = logging.getLogger("dice-server")

# Initialize MCP server - NO PROMPT PARAMETER!
mcp = FastMCP("dice")

# Limits to keep things sane
MAX_ROLLS = 100
MAX_SIDES = 1000
MAX_DICE_PER_ROLL = 100


# === UTILITY FUNCTIONS ===

def parse_dice_notation(notation):
    """Parse strings like '2d6+3', 'd20', or '4d6-1' into (count, sides, modifier)."""
    cleaned = notation.strip().lower().replace(" ", "")
    match = re.fullmatch(r"(\d*)d(\d+)([+-]\d+)?", cleaned)
    if not match:
        return None
    count_str, sides_str, modifier_str = match.groups()
    count = int(count_str) if count_str else 1
    sides = int(sides_str)
    modifier = int(modifier_str) if modifier_str else 0
    return count, sides, modifier


def roll_one_die(sides):
    """Roll a single die with the given number of sides."""
    return random.randint(1, sides)


# === MCP TOOLS ===

@mcp.tool()
async def flip_coin(times: str = "1") -> str:
    """Flip a coin one or more times and return heads or tails for each flip."""
    logger.info(f"Executing flip_coin with times={times}")
    try:
        num_times = int(times) if times.strip() else 1
        if num_times < 1:
            return "❌ Error: Number of flips must be at least 1"
        if num_times > MAX_ROLLS:
            return f"❌ Error: Please request {MAX_ROLLS} flips or fewer at a time"

        results = [random.choice(["Heads", "Tails"]) for _ in range(num_times)]

        if num_times == 1:
            return f"🪙 {results[0]}!"

        heads_count = results.count("Heads")
        tails_count = results.count("Tails")
        results_str = ", ".join(results)
        return (
            f"🪙 Flips: {results_str}\n"
            f"📊 Summary: {heads_count} Heads, {tails_count} Tails"
        )
    except ValueError:
        return f"❌ Error: '{times}' is not a valid number of flips"
    except Exception as e:
        logger.error(f"Error in flip_coin: {e}")
        return f"❌ Error: {str(e)}"


@mcp.tool()
async def roll_dice(notation: str = "1d20") -> str:
    """Roll dice using standard notation like 2d6+3, d20, or 4d6-1 and return the total."""
    logger.info(f"Executing roll_dice with notation={notation}")
    try:
        if not notation.strip():
            return "❌ Error: Dice notation is required, e.g. '1d20' or '2d6+3'"

        parsed = parse_dice_notation(notation)
        if parsed is None:
            return f"❌ Error: '{notation}' is not valid dice notation. Try formats like 'd20', '2d6', or '3d8+2'"

        count, sides, modifier = parsed

        if count < 1 or count > MAX_DICE_PER_ROLL:
            return f"❌ Error: Number of dice must be between 1 and {MAX_DICE_PER_ROLL}"
        if sides < 2 or sides > MAX_SIDES:
            return f"❌ Error: Dice must have between 2 and {MAX_SIDES} sides"

        rolls = [roll_one_die(sides) for _ in range(count)]
        subtotal = sum(rolls)
        total = subtotal + modifier

        rolls_str = ", ".join(str(r) for r in rolls)
        modifier_str = f" {'+' if modifier >= 0 else '-'} {abs(modifier)}" if modifier else ""

        if count == 1 and not modifier:
            return f"🎲 Rolled {notation}: {total}"

        return (
            f"🎲 Rolled {notation}\n"
            f"Rolls: [{rolls_str}]{modifier_str}\n"
            f"✅ Total: {total}"
        )
    except Exception as e:
        logger.error(f"Error in roll_dice: {e}")
        return f"❌ Error: {str(e)}"


@mcp.tool()
async def roll_advantage(modifier: str = "0") -> str:
    """Roll two d20s and keep the higher result, applying an optional modifier, D&D advantage."""
    logger.info(f"Executing roll_advantage with modifier={modifier}")
    try:
        mod = int(modifier) if modifier.strip() else 0
        roll1 = roll_one_die(20)
        roll2 = roll_one_die(20)
        kept = max(roll1, roll2)
        total = kept + mod
        modifier_str = f" {'+' if mod >= 0 else '-'} {abs(mod)}" if mod else ""

        return (
            f"🎲 Advantage roll: [{roll1}, {roll2}]{modifier_str}\n"
            f"✅ Kept the higher roll ({kept}) → Total: {total}"
        )
    except ValueError:
        return f"❌ Error: '{modifier}' is not a valid modifier"
    except Exception as e:
        logger.error(f"Error in roll_advantage: {e}")
        return f"❌ Error: {str(e)}"


@mcp.tool()
async def roll_disadvantage(modifier: str = "0") -> str:
    """Roll two d20s and keep the lower result, applying an optional modifier, D&D disadvantage."""
    logger.info(f"Executing roll_disadvantage with modifier={modifier}")
    try:
        mod = int(modifier) if modifier.strip() else 0
        roll1 = roll_one_die(20)
        roll2 = roll_one_die(20)
        kept = min(roll1, roll2)
        total = kept + mod
        modifier_str = f" {'+' if mod >= 0 else '-'} {abs(mod)}" if mod else ""

        return (
            f"🎲 Disadvantage roll: [{roll1}, {roll2}]{modifier_str}\n"
            f"✅ Kept the lower roll ({kept}) → Total: {total}"
        )
    except ValueError:
        return f"❌ Error: '{modifier}' is not a valid modifier"
    except Exception as e:
        logger.error(f"Error in roll_disadvantage: {e}")
        return f"❌ Error: {str(e)}"


@mcp.tool()
async def roll_ability_scores(count: str = "6") -> str:
    """Generate D&D ability scores by rolling 4d6 and dropping the lowest die each time."""
    logger.info(f"Executing roll_ability_scores with count={count}")
    try:
        num_scores = int(count) if count.strip() else 6
        if num_scores < 1 or num_scores > 12:
            return "❌ Error: Number of scores must be between 1 and 12"

        scores = []
        details = []
        for _ in range(num_scores):
            dice = [roll_one_die(6) for _ in range(4)]
            dropped = min(dice)
            kept = sorted(dice, reverse=True)[:3]
            score = sum(kept)
            scores.append(score)
            details.append(f"[{', '.join(str(d) for d in dice)}] drop {dropped} → {score}")

        details_str = "\n".join(f"  Score {i+1}: {d}" for i, d in enumerate(details))
        scores_str = ", ".join(str(s) for s in scores)

        return (
            f"📊 Ability Scores (4d6 drop lowest):\n"
            f"{details_str}\n"
            f"✅ Scores: {scores_str}"
        )
    except ValueError:
        return f"❌ Error: '{count}' is not a valid number of scores"
    except Exception as e:
        logger.error(f"Error in roll_ability_scores: {e}")
        return f"❌ Error: {str(e)}"


# === SERVER STARTUP ===
if __name__ == "__main__":
    logger.info("Starting Dice Roller MCP server...")

    try:
        mcp.run(transport='stdio')
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)