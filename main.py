import os
import discord
import sqlite3
from discord.ext import commands

TOKEN = os.getenv("DISCORD_TOKEN")
PREFIX = "!"

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents)

db = sqlite3.connect("stock.db")
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS stock (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    code TEXT NOT NULL
)
""")
db.commit()

CATEGORIES = ["steam", "mcfa", "vcc", "proxies", "streaming"]

@bot.event
async def on_ready():
    print(f"Local Drops online as {bot.user}")

@bot.command()
async def help(ctx):
    await ctx.send(
        "**LOCAL DROPS COMMANDS**\n"
        "`!help` - Show commands\n"
        "`!stock` - View stock (admin)\n"
        "`!addstock category code` - Add redeem code (admin)\n"
        "`!steam amount` - Claim Steam codes (admin)\n"
        "`!vcc amount` - Claim VCC redeem codes (admin)\n"
        "`!mcfa amount` - Claim MCFA redeem codes (admin)\n"
        "`!proxies amount` - Claim authorized codes (admin)\n"
        "`!streaming amount` - Claim streaming redeem codes (admin)"
    )

@bot.command()
@commands.has_permissions(administrator=True)
async def addstock(ctx, category, *, code):
    category = category.lower()

    if category not in CATEGORIES:
        return await ctx.send("Invalid category.")

    cursor.execute(
        "INSERT INTO stock (category, code) VALUES (?, ?)",
        (category, code)
    )
    db.commit()
    await ctx.send(f"Added stock to {category}.")

@bot.command()
@commands.has_permissions(administrator=True)
async def stock(ctx):
    cursor.execute(
        "SELECT category, COUNT(*) FROM stock GROUP BY category"
    )
    counts = dict(cursor.fetchall())

    message = "\n".join(
        f"**{c.upper()}:** {counts.get(c, 0)}"
        for c in CATEGORIES
    )
    await ctx.send(message)

async def claim_stock(ctx, category, amount):
    if not ctx.author.guild_permissions.administrator:
        return await ctx.send("Admins only.")

    if amount < 1 or amount > 20:
        return await ctx.send("Choose an amount between 1 and 20.")

    cursor.execute(
        "SELECT id, code FROM stock WHERE category=? ORDER BY id LIMIT ?",
        (category, amount)
    )
    items = cursor.fetchall()

    if len(items) != amount:
        return await ctx.send("Not enough stock available.")

    ids = [item[0] for item in items]
    codes = [item[1] for item in items]

    cursor.executemany(
        "DELETE FROM stock WHERE id=?",
        [(i,) for i in ids]
    )
    db.commit()

    try:
        await ctx.author.send(
            f"Your {category.upper()} redeem codes:\n" +
            "\n".join(f"`{code}`" for code in codes)
        )
        await ctx.send("Codes sent privately. Stock updated.")
    except discord.Forbidden:
        await ctx.send("Please enable DMs and try again.")

@bot.command()
async def steam(ctx, amount: int):
    await claim_stock(ctx, "steam", amount)

@bot.command()
async def vcc(ctx, amount: int):
    await claim_stock(ctx, "vcc", amount)

@bot.command()
async def mcfa(ctx, amount: int):
    await claim_stock(ctx, "mcfa", amount)

@bot.command()
async def proxies(ctx, amount: int):
    await claim_stock(ctx, "proxies", amount)

@bot.command()
async def streaming(ctx, amount: int):
    await claim_stock(ctx, "streaming", amount)

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("Please provide the required amount or information.")
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("Admins only.")
    else:
        raise error

if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN environment variable is missing")

bot.run(TOKEN)
