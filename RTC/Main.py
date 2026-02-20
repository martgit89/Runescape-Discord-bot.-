import discord
from discord.ext import commands
from discord import Embed
from datetime import datetime
import datetime
import json
import asyncio
import random
from discord.ext import commands

intents = discord.Intents.default()
intents.message_content = True

client = commands.Bot(command_prefix='!', intents=intents)

# Store the current hosts and challenge details
current_hosts = []  # Use a list to store multiple hosts
challenges = {'counter': 0, 'max_games': 2}

# Add this global variable to store the information about bets
bets_data = {}

# Helper function to load bets from bets.json
def load_bets():
    global bets_data
    try:
        with open("bets.json", "r") as f:
            bets_data = json.load(f)
    except FileNotFoundError:
        bets_data = {}

# Helper function to save bets to bets.json
def save_bets():
    with open("bets.json", "w") as f:
        json.dump(bets_data, f, indent=4)


#Ensures that the bot is active. 
@client.event
async def on_ready():
    print("Bot is ready")

# Helper function to check if there is at least one host
async def check_host(ctx):
    global current_hosts
    if not current_hosts:
        await ctx.send("No hosts available. Use `!host` to become a host.")
        return False
    return True

#The game logic for the gaming functionality i.e. user reactions, deposits, withdrawals etc. 
async def handle_challenge(ctx, challenger, challengee, game, amount):
    global challenges
    challenges['counter'] += 1  # Increment the game counter
    em = discord.Embed(description=f"⚔ {challengee.mention}, {challenger.mention} has challenged you to {game} for {amount}! React with ✅ to accept or ❌ to deny the challenge.", color=discord.Color.yellow())
    em.timestamp = datetime.datetime.utcnow()
    message = await ctx.send(embed=em)
    challenges[message.id] = {'challenger': challenger.id, 'challengee': challengee.id, 'game': game, 'amount': amount}

    # Add reactions for accepting and denying the challenge
    await message.add_reaction("✅")
    await message.add_reaction("❌")

    def check(reaction, user):
        return user.id == challengee.id and str(reaction.emoji) in ["✅", "❌"]

    try:
        reaction, user = await client.wait_for('reaction_add', timeout=60, check=check)
    except asyncio.TimeoutError:
        await ctx.send("Challenge timed out. No response from the challenged user.")
        challenges.pop(message.id)  # Remove the challenge entry
        return

    if reaction is not None and str(reaction.emoji) == "✅":
        await ctx.send(f"{challengee.mention} has accepted the challenge!")

        # Ask users to deposit their bets
        await ctx.send("Please react with ✅ to deposit your bets into the host's bank.")
        challenges[message.id]['bets_placed'] = True

        # Wait for both users to deposit bets
        for _ in range(2):
            try:
                bet_reaction, bet_user = await client.wait_for('reaction_add', timeout=60, check=lambda r, u: u.id in [challenger.id, challengee.id] and str(r.emoji) == "✅")
            except asyncio.TimeoutError:
                await ctx.send("Betting timed out. One or both users did not deposit their bets.")
                challenges.pop(message.id)  # Remove the challenge entry
                return

            if str(bet_reaction.emoji) == "✅":
                # Check if the user has enough funds
                if await update_bank(bet_user, -1 * amount, 'wallet'):
                    host = current_hosts[0]  # Use the first host for simplicity, you may modify this logic
                    await update_bank(host, amount, 'bank')  # Deposit to the host's bank

                    # Update the bet amount in the user's data
                    bal = await get_bank_data()
                    bet_amount = bal[str(bet_user.id)].get('bet_amount', 0)
                    bet_amount += amount
                    bal[str(bet_user.id)]['bet_amount'] = bet_amount

                    with open('bank.json', 'w') as f:
                        json.dump(bal, f)

                    await ctx.send(f"{bet_user.mention} has deposited {amount} into the bank. You have now betted a total of {bet_amount}.")
                else:
                    await ctx.send(f"{bet_user.mention}, you don't have enough funds to participate in the challenge. Challenge canceled.")
                    challenges.pop(message.id)  # Remove the challenge entry
                    return

        await ctx.send("Bets have been placed. Please press ✅ to continue.")
        # Wait for both users to press ✅ to continue
        continue_check = lambda m: m.author.id in [challenger.id, challengee.id] and str(m.content) == "✅"
        await client.wait_for('message', timeout=60, check=continue_check)

        await ctx.send("Please select the game.")
        # Implement game logic here
    elif reaction is not None and str(reaction.emoji) == "❌":
        await ctx.send(f"{challengee.mention} has denied the challenge.")
    else:
        await ctx.send("Unexpected error occurred while processing the challenge.")

    # Check if the maximum number of games has been reached
    if challenges['counter'] >= challenges['max_games']:
        await ctx.send("Maximum number of games reached. Ending the game.")
        # Add your logic for ending the game here
        challenges['counter'] = 0  # Reset the game counter after ending the game
        
@client.command()
async def cmds(ctx):
    embed = discord.Embed(
        title="List of Available Commands",
        description="Here are the commands you can use:",
        color=discord.Color.blue()
    )
    embed.add_field(
        name="!8ball [question]",
        value="Ask the magic 8-ball a question.",
        inline=False
    )
    embed.add_field(
        name="!ticket",
        value="Generates a ticket within the channel for admin support.",
        inline=False
    )
    embed.add_field(
        name="!whois [@username]",
        value="Shows the details of a specific user in the channel.",
        inline=False
    )
    embed.add_field(
        name="!sm [@username] [amount]",
        value="Send money to another user.",
        inline=False
    )
    embed.add_field(
        name="!cashin",
        value="Alert the host that you want to cash in RS3.",
        inline=False
    )
    embed.add_field(
        name="!cashout [@username] [amount]",
        value="Alert the host that you want to cash out RS3.",
        inline=False
    )
    embed.add_field(
        name="!house",
        value="Check the server's balance if you are a Discord admin member.",
        inline=False
    )
    embed.add_field(
        name="!whoishosting",
        value="Shows members who are currently hosting.",
        inline=False
    )
    embed.add_field(
        name="!bw",
        value="Check the total bet amount.",
        inline=False
    )
    embed.add_field(
        name="!w",
        value="Check your RS3 wallet balance.",
        inline=False
    )
    embed.add_field(
        name="!slots [amount]",
        value="Play the slot machine with a specified amount.",
        inline=False
    )
    embed.add_field(
        name="!game",
        value="View game commands and instructions.",
        inline=False
    )
    embed.set_footer(text="Timestamp: {}".format(ctx.message.created_at))
    await ctx.send(embed=embed)
        
#Ask the magic !8ball a question#
@client.command(aliases=['8ball'])
async def _8ball(ctx, *, question):
    responses = ['It is certain',
                 'It is decidedly so',
                 'Without a doubt',
                 'Yes',
                 'Most likely',
                 'Outlook good',
                 'Outlook not so good',
                 "No",
                 "Shake me harder",
                 'Ask me again later',
                 'Maybe']
    await ctx.send(f'Question: {question}\nanswer: {random.choice(responses)}')

#Generates a ticket within the channel when the user enters !ticket#
@client.command() 
async def ticket(ctx):
    guild = ctx.guild
    category = discord.utils.get(guild.categories, name="welcome") 
    ticket = await ctx.guild.create_text_channel(f"🚨{ctx.author.name}🚨", category=category) 
    await ticket.send(f"Please input request below and a member of the admin team will be with you as soon as possible! #{ticket}")
# Mentioning the admins
    admin_usernames = ["mart_89", "Rose", "One2LookOut4", "Rouge"]
    admin_mentions = [f"<@{admin_username}>" for admin_username in admin_usernames]
    admin_alert_message = f"New ticket created by {ctx.author.mention}! {', '.join(admin_mentions)} please check it out."
# Sending alert message to the admins
    for admin_username in admin_usernames:
        admin = discord.utils.get(guild.members, name=admin_username)
        if admin:
            await admin.send(admin_alert_message)
            
#Shows the details of a specific user in the channel when the user enters !whois @username#
@client.command()
async def whois(ctx,user:discord.Member=None):
    embed = discord.Embed(colour=user.color,timestamp=ctx.message.created_at)
    embed.set_author(name=f"User Info - {user}🧙‍♂️"),
    embed.set_footer(text=f'Requested by - {ctx.author}')
    embed.add_field(name='ID🎫',value=user.id,inline=False)
    embed.add_field(name='Name🔍',value=user.display_name,inline=False)
    embed.add_field(name='Created at🖥',value=user.created_at,inline=False)
    embed.add_field(name='Joined at:🖥',value=user.joined_at,inline=False)
    embed.add_field(name='Bot?🤖',value=user.bot,inline=False)
    await ctx.send(embed=embed)

    
#The send money to another user command !sm @username 1m or 1b for example. 
@client.command()
async def sm(ctx, member: discord.Member, amount_str: str):
    await open_account(ctx.author)
    await open_account(member)
    suffixes = {"m": 1000000, "b": 1000000000}
    amount_str = amount_str.lower()
    if amount_str[-1] in suffixes:
        try:
            amount = float(amount_str[:-1])
            suffix = amount_str[-1]
            if suffix in suffixes:
                amount *= suffixes[suffix]
                amount = int(amount)
                bal = await update_bank(ctx.author)
                if amount > bal[0]:
                    em = discord.Embed(
                        title=f'❌ You do not have sufficient balance ❌',
                        color=discord.Color.red()
                    )
                    em.timestamp = datetime.datetime.utcnow()
                    await ctx.send(embed=em)
                elif amount <= 0:
                    em = discord.Embed(
                        title=f'❗ Amount must be positive ❗',
                        color=discord.Color.red()
                    )
                    em.timestamp = datetime.datetime.utcnow()
                    await ctx.send(embed=em)
                else:
                    await update_bank(ctx.author, -1 * amount, 'wallet')
                    await update_bank(member, amount, 'wallet')
# Display the amount in the shortened format
                    if amount >= 1000000000:
                        amount_display = f'{amount // 1000000000}b'
                    elif amount >= 1000000:
                        amount_display = f'{amount // 1000000}m'
                    else:
                        amount_display = str(amount)

                    em = discord.Embed(
                        title=f'{ctx.author.name} sent {amount_display} to {member}',
                        color=discord.Color.green()
                    )
                    em.timestamp = datetime.datetime.utcnow()
                    await ctx.send(embed=em)
            else:
                em = discord.Embed(
                    title=f'❌ Invalid suffix. Use "M" or "B" ❌',
                    color=discord.Color.red()
                )
                em.timestamp = datetime.datetime.utcnow()
                await ctx.send(embed=em)
        except ValueError:
            em = discord.Embed(
                title=f'❌ Invalid format. Use a numeric value followed by "M" or "B" ❌',
                color=discord.Color.red()
            )
            em.timestamp = datetime.datetime.utcnow()
            await ctx.send(embed=em)
    else:
        em = discord.Embed(
            title=f'❌ Invalid format. Use a numeric value followed by "M" or "B" ❌',
            color=discord.Color.red()
        )
        em.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=em)


#The cashin command to alert the host that a user wants to cashin RS3 !cashin 5m for example.
@client.command()
async def cashin(ctx):
    em = discord.Embed(description=f"💰A cashier will be with you as soon as possible for cash in!💰", color=discord.Color.green())
    em.timestamp = datetime.datetime.utcnow()
    await ctx.send(embed=em)

#The cashout command to alert the host that a user wants to cashin RS3 !cashout 5m for example.
@client.command()
async def cashout(ctx):
    em = discord.Embed(description=f"💰A cashier will be with you as soon as possible for cash in!💰", color=discord.Color.green())
    em.timestamp = datetime.datetime.utcnow()
    await ctx.send(embed=em)

#The host command.. cannot be accessed by non admins !house    
@client.command()
async def house(ctx):
    embed = discord.Embed(title=f'⚠ARE YOU A DISCORD ADMIN MEMBER? yes no⚠', color=discord.Color.red())
    embed.timestamp = datetime.datetime.utcnow()
    await ctx.channel.send(embed=embed)
    def check(m):
        return m.author == ctx.author
    while True:
        try:
            message = await client.wait_for('message', timeout=200, check=check)
            if "yes" in message.content:
                # Load host.json file
                try:
                    with open('host.json', 'r') as f:
                        host_data = json.load(f)
                    host_balance = host_data.get("host_balance", "N/A")

                    formatted_balance = format_balance(host_balance)

                    embed = discord.Embed(
                        title=f'🟢RTC Server Host Balance🟢',
                        description=f'Host Balance: {formatted_balance}',
                        color=discord.Color.green()
                    )
                    embed.timestamp = datetime.datetime.utcnow()
                    await ctx.channel.send(embed=embed)
                    return
                except FileNotFoundError:
                    await ctx.send("host.json not found!")
                    return
            elif "no" in message.content:
                embed = discord.Embed(
                    title=f'⚠ADMIN ONLY.. NO ACCESS!!⚠',
                    color=discord.Color.green()
                )
                embed.timestamp = datetime.datetime.utcnow()
                await ctx.channel.send(embed=embed)
                return
            else:
                await ctx.send("invalid input")
        except asyncio.TimeoutError:
            await ctx.send("Out of Time")
            return
def format_balance(balance):
    if isinstance(balance, int):
        if balance >= 10**9:  # Billion
            return f'{balance // 10**9}b'
        elif balance >= 10**6:  # Million
            return f'{balance // 10**6}m'
        else:
            return str(balance)
    else:
        return str(balance)


#The host command !host multiple people are able to host the game. 
@client.command()
async def host(ctx):
    global current_hosts
    current_hosts.append(ctx.author)
    em = Embed(description=f"🧝‍♂️ {ctx.author.mention} is now hosting games and events. 🧞‍♂️", color=discord.Color.green())
    em.timestamp = datetime.datetime.utcnow()
    await ctx.send(embed=em)

#For a host to remove themselves as a host !unhost
@client.command()
async def unhost(ctx):
    global current_hosts
    if ctx.author in current_hosts:
        current_hosts.remove(ctx.author)
        em = Embed(description=f"🧝‍♂️ {ctx.author.mention} is no longer hosting. 🧞‍♂️", color=discord.Color.red())
        em.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=em)
    else:
        await ctx.send("You are not currently hosting.")

#Shows members of the group who is currently hosting. .
@client.command()
async def whoishosting(ctx):
    if current_hosts:
        hosts_mentions = ', '.join([host.mention for host in current_hosts])
        embed = discord.Embed(description=f"🧝‍♂️ {hosts_mentions} is currently hosting games and events. 🧞‍♂️", color=discord.Color.green())
        embed.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=embed)
    else:
        embed = discord.Embed(description="No one is currently hosting.", color=discord.Color.red())
        embed.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=embed)

#Shows how much the user has available within their betting wallet !bw
@client.command()
async def bw(ctx):
    await open_account(ctx.author)
    user = ctx.author
    users = await get_bet_data()
    bet_amount = users[str(user.id)].get("Bet amount", 0)
    formatted_bet_amount = format_amount_exact(bet_amount)
    em = discord.Embed(title=f'💰 {ctx.author.name} Total bet amount 💰', color=discord.Color.red())
    em.add_field(name="Bet Amount", value=formatted_bet_amount)
    em.timestamp = datetime.datetime.utcnow()
    await ctx.send(embed=em)
# Function to format the amount with exact precision
def format_amount_exact(amount):
    if amount >= 1_000_000_000:
        return f"{amount / 1_000_000_000:.2f}B"
    elif amount >= 1_000_000:
        return f"{amount / 1_000_000:.2f}M"
    else:
        return f"{amount:.2f}"

#The command to check a users personal wallet when user enters !w#
@client.command()
async def w(ctx):
    await open_account(ctx.author)
    user = ctx.author
    users = await get_bank_data()
    wallet_amt = users[str(user.id)]["wallet"]
    formatted_wallet = format_wallet(wallet_amt)
    em = discord.Embed(title=f'💰{ctx.author.name} RS3 Wallet💰', color=discord.Color.red())
    em.add_field(name="Wallet", value=formatted_wallet)
    em.timestamp = datetime.datetime.utcnow()
    await ctx.send(embed=em)
# Function to format wallet amounts with "Million" and "Billion"
def format_wallet(amount):
    if amount >= 1000000000:
        return f'{amount/1000000000:.2f} B'
    elif amount >= 1000000:
        return f'{amount/1000000:.2f} M'
    else:
        return str(amount)
    
#Slot machine command when user enters !slots 50m or 3b
@client.command(pass_context=True)
async def slots(ctx, amount_str=None):
    await open_account(ctx.author)

    # Define a dictionary to map suffixes to their respective multipliers
    suffixes = {"m": 1000000, "b": 1000000000}

    if amount_str is None:
        em = discord.Embed(title=f'❓ Please enter an amount ❓', color=discord.Color.red())
        em.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=em)
        return

    # Convert the input amount string to lowercase
    amount_str = amount_str.lower()

    # Check if the input amount string ends with a valid suffix
    if amount_str[-1] in suffixes:
        try:
            # Extract the numeric value and suffix
            amount = float(amount_str[:-1])
            suffix = amount_str[-1]

            # Check if the suffix is valid
            if suffix in suffixes:
                # Apply the multiplier to the value
                amount *= suffixes[suffix]
                amount = int(amount)  # Convert to integer
            else:
                em = discord.Embed(
                    title=f'❌ Invalid suffix. Use "M" or "B" ❌',
                    color=discord.Color.red()
                )
                em.timestamp = datetime.datetime.utcnow()
                await ctx.send(embed=em)
                return
        except ValueError:
            em = discord.Embed(
                title=f'❌ Invalid format. Use a numeric value followed by "M" or "B" ❌',
                color=discord.Color.red()
            )
            em.timestamp = datetime.datetime.utcnow()
            await ctx.send(embed=em)
            return
    else:
        try:
            amount = int(amount_str)
        except ValueError:
            em = discord.Embed(
                title=f'❌ Invalid format. Use a numeric value ❌',
                color=discord.Color.red()
            )
            em.timestamp = datetime.datetime.utcnow()
            await ctx.send(embed=em)
            return

    bal = await update_wallet(ctx.author, 0)  # Ensure user wallet is created
    if amount > bal:
        em = discord.Embed(
            title=f'❌ You do not have sufficient balance ❌',
            color=discord.Color.red()
        )
        em.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=em)
        return
    if amount <= 0:
        em = discord.Embed(
            title=f'❗ Amount must be positive ❗',
            color=discord.Color.red()
        )
        em.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=em)
        return

    slots = ['🧝‍♂️', '🧞‍♂️', '🐲', '🧭', '👑', '⚔']
    slot1 = slots[random.randint(0, 5)]
    slot2 = slots[random.randint(0, 5)]
    slot3 = slots[random.randint(0, 5)]
    slotOutput = '| :{}: | :{}: | :{}: |\n'.format(slot1, slot2, slot3)
    ok = discord.Embed(title="RTC slot machine", color=discord.Color(0xFFEC))
    ok.add_field(name="{}\nWon".format(slotOutput), value=f'You won {2 * amount} coins')
    won = discord.Embed(title="Slots Machine", color=discord.Color(0xFFEC))
    won.add_field(name="{}\nWon".format(slotOutput), value=f'You won {3 * amount} coins')
    lost = discord.Embed(title="Slots Machine", color=discord.Color(0xFFEC))
    lost.add_field(name="{}\nLost".format(slotOutput), value=f'You lost {1 * amount} coins')

    if slot1 == slot2 == slot3:
        await update_wallet(ctx.author, 3 * amount)  # Update user's wallet
        await update_host_balance(-3 * amount)  # Deduct winning from host's balance
        await ctx.send(embed=won)
    elif slot1 == slot2:
        await update_wallet(ctx.author, 2 * amount)  # Update user's wallet
        await update_host_balance(-2 * amount)  # Deduct winning from host's balance
        await ctx.send(embed=ok)
    else:
        await update_wallet(ctx.author, -1 * amount)  # Update user's wallet
        await update_host_balance(1 * amount)  # Add losing amount to host's balance
        await ctx.send(embed=lost)

@client.command(name='game')
async def game_help(ctx):
    help_embed = discord.Embed(
        title="Game Commands Help",
        description=(
            "Welcome to the game commands!\n"
            "To challenge another user to a game, use the command:\n"
            "`!challenge @username game_name time_limit`\n"
            "Available game names: coin, fireice, yesno\n"
            "Example: `!challenge @opponent coin 1m`\n\n"
            "To deposit bets, use the command:\n"
            "`!db amount`\n"
            "Example: `!db 1m`\n\n"
            "To play the Coin Toss game, use the command:\n"
            "`!coin choice @opponent bet_amount`\n"
            "Available choices: `!H` for heads, `!T` for tails\n"
            "Example: `!coin !H @opponent 1m`\n\n"
            "To play the Fire and Ice game, use the command:\n"
            "`!fireice choice @opponent bet_amount`\n"
            "Available choices: `!F` for fire, `!I` for ice\n"
            "Example: `!fireice !F @opponent 1m`\n\n"
            "To play the Yes or No game, use the command:\n"
            "`!yesno choice @opponent bet_amount`\n"
            "Available choices: `!Y` for yes, `!N` for no\n"
            "Example: `!yesno !Y @opponent 1m`\n\n"
            "To withdraw bets, use the command:\n"
            "`!wb amount`\n"
            "Example: `!wb 500m`\n"
        ),
        color=0x3498db,  # Set the embed color to a nice blue shade
        timestamp=datetime.datetime.utcnow()  # Add a timestamp to the embed
    )

    await ctx.send(embed=help_embed)

#The command functionality to channge a user to a game !challenge @username coin, yesno, or headstails 1m or 6b for example.
@client.command()
async def challenge(ctx, member: discord.Member, game_name: str, time_limit: str):
    if ctx.author not in current_hosts:
        await ctx.send("No host is currently available.")
        return
# Create an embed for the challenge message
    embed = discord.Embed(title=f"Challenge from {ctx.author.display_name}", description=f"{member.mention}, {ctx.author.mention} wants to challenge you to play {game_name} with a bet of {time_limit} each.", color=discord.Color.blue())
    embed.set_footer(text="React with ✅ to accept or ❌ to deny.")
# Send challenge message with embed
    challenge_message = await ctx.send(embed=embed)
# Add reactions to the message
    await challenge_message.add_reaction('✅')
    await challenge_message.add_reaction('❌')
    def check(reaction, user):
        return user == member and str(reaction.emoji) in ['✅', '❌'] and reaction.message.id == challenge_message.id
    reaction, _ = await client.wait_for('reaction_add', check=check)
    if str(reaction.emoji) == '✅':
        response_embed = discord.Embed(title="Challenge Accepted!", description=f"{member.mention} has accepted the challenge! Both players must now enter !db {time_limit}.", color=discord.Color.green())
        await ctx.send(embed=response_embed)
    else:
        response_embed = discord.Embed(title="Challenge Denied", description=f"{member.mention} has denied the challenge.", color=discord.Color.red())
        await ctx.send(embed=response_embed)
        
#The deposit bet functionaility which only works when there is a host available !db 1m or 1b for example.        
@client.command()
async def db(ctx, amount: str):
    # Check if there are hosts available
    if not current_hosts:
        await ctx.send("No hosts available. Please wait for a host to start hosting games.")
        return
# Convert bet amount to numeric value
    bet_amount = await convert_to_numeric(amount)
    if bet_amount is None:
        invalid_amount_embed = Embed(
            title="Invalid Bet Amount",
            description="Please enter a valid bet amount.",
            color=discord.Color.red()
        )
        await ctx.send(embed=invalid_amount_embed)
        return
    if bet_amount <= 0:
        negative_amount_embed = Embed(
            title="Negative Bet Amount",
            description="Please enter a positive bet amount.",
            color=discord.Color.red()
        )
        await ctx.send(embed=negative_amount_embed)
        return
# Ensure the user has enough funds
    user_wallet, user_bank = await update_bank(ctx.author, 0, 'wallet')
    if user_wallet < bet_amount:
        insufficient_funds_embed = Embed(
            title="Insufficient Funds",
            description="You don't have enough balance to place this bet.",
            color=discord.Color.red()
        )
        await ctx.send(embed=insufficient_funds_embed)
        return
# Transfer the amount from the user's wallet to bets
    await update_wallet(ctx.author, -bet_amount)
    await update_bet_amount(ctx.author, bet_amount)
# Create an embed for the bet message
    bet_embed = Embed(
        title=f"{ctx.author.display_name} placed a bet",
        description=f"{ctx.author.mention} placed a bet of {format_amount_exact(bet_amount)}",
        color=discord.Color.blue()
    )
    bet_embed.set_footer(text="Good luck!")
    await ctx.send(embed=bet_embed)
def format_amount_exact(amount):
    if amount >= 1_000_000_000:
        return f"{amount / 1_000_000_000:.0f}B"
    elif amount >= 1_000_000:
        return f"{amount / 1_000_000:.0f}M"
    else:
        return f"{amount:.0f}"
def parse_bet_amount(amount_str: str) -> int:
    suffixes = {"m": 999999999, "b": 999999999999}
    try:
        amount_str = amount_str.lower()
        suffix = amount_str[-1]
        if suffix in suffixes:
            amount = float(amount_str[:-1]) * suffixes[suffix]
            return int(amount[3:-1])
        else:
            return int(amount_str)
    except ValueError:
        return None
async def update_bank(user, change=0, mode='wallet'):
    # This function should interact with your database or data storage system to update the user's balance
    users = await get_bank_data()

    if str(user.id) not in users:
        users[str(user.id)] = {'wallet': 0, 'Bet amount': 0}

    if mode == 'wallet':
        users[str(user.id)]['wallet'] += change
    elif mode == 'bank':
        users[str(user.id)]['bank'] += change

    with open('bank.json', 'w') as f:
        json.dump(users, f, indent=4)
        return users[str(user.id)]['wallet'], users[str(user.id)]['bank']
async def update_bet(user, amount):
    # Load current bet balances from bets.json
    with open('bets.json', 'r') as file:
        bets = json.load(file)
# Update the user's bet balance
    user_id = str(user.id)
    bets[user_id] = bets.get(user_id, {'Bet amount': 0})
    bets[user_id]['Bet amount'] += amount
# Save the updated bet balances back to bets.json
    with open('bets.json', 'w') as file:
        json.dump(bets, file)
        return bets[user_id]['Bet amount']
    
#The heads or tails command which provides code for game functionality !coin !H or T @username 1m or 5b for example. 
@client.command(aliases=['H', 'T'])
async def coin(ctx, choice: str, opponent: discord.Member, bet_amount: str):
    # Convert bet amount to numeric value
    bet_amount = await convert_to_numeric(bet_amount)
# Check if the user has sufficient balance for the bet
    user_balance = await update_bank(ctx.author)
    user_bet_balance = await update_bet(ctx.author, 0)
    if bet_amount is None:
        embed = discord.Embed(title="Invalid Bet Amount", description="Please enter a valid bet amount.", color=0xFF0000)
        embed.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=embed)
        return
    if bet_amount <= 0:
        embed = discord.Embed(title="Invalid Bet Amount", description="Please enter a positive bet amount.", color=0xFF0000)
        embed.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=embed)
        return
    if bet_amount > user_bet_balance:
        embed = discord.Embed(title="Insufficient Bet Balance", description="You don't have enough bet balance to place this bet.", color=0xFF0000)
        embed.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=embed)
        return
    # Check if there is a host available
    if not current_hosts:
        await ctx.send("No hosts available. Please wait for a host to start hosting games.")
        return
    # Perform the heads or tails choice
    head_tail_result = random.choice(['!H', '!T'])
    await asyncio.sleep(2)  # Adding a delay for suspense
# Prompt the opponent to enter their choice
    embed = discord.Embed(title="Heads or Tails", description=f"{opponent.mention}, please enter your choice: `!H` for heads or `!T` for tails.", color=0xffd700)
    embed.timestamp = datetime.datetime.utcnow()
    await ctx.send(embed=embed)
    def check_choice(message):
        return message.author == opponent and message.content.upper() in ['!H', '!T']
    try:
        opponent_choice_message = await client.wait_for('message', check=check_choice)
        opponent_choice = opponent_choice_message.content.upper()
    except asyncio.TimeoutError:
        return
    # Determine the winner and adjust bet amounts
    if head_tail_result == '!H':
        winner = ctx.author if opponent_choice == '!T' else opponent
    else:
        winner = ctx.author if opponent_choice == '!H' else opponent
# Calculate the total winnings
    total_winnings = bet_amount * 1.9
# Update winner's bet amount
    winner_bet_amount = await update_bet(winner, total_winnings)
# Calculate loser's loss
    loser_loss = bet_amount * 1.9
# Update loser's bet amount
    loser_bet_amount = await update_bet(ctx.author if winner == opponent else opponent, -loser_loss)
# Transfer 0.1 times the winnings to the host
    host_commission = total_winnings * 0.1
    await update_host_balance(host_commission)
# Format the bet amount with suffixes
    formatted_bet_amount = format_bet_amount(bet_amount)
# Send the result with an embed
    embed_result = discord.Embed(title="Heads or Tails Result", color=0x00ff00)
    embed_result.add_field(name="Result", value=f"The result is {head_tail_result}.", inline=False)
    embed_result.add_field(name="Winner", value=f"{winner.mention} wins {formatted_bet_amount} RS3!", inline=False)
    embed_result.timestamp = datetime.datetime.utcnow()
    await ctx.send(embed=embed_result)

#The Fire and Ice command which provides code for game functionality !fireice !F or !I @username 1m or 5b for example. 
@client.command(aliases=['F', 'I'])
async def fireice(ctx, choice: str, opponent: discord.Member, bet_amount: str):
    # Convert bet amount to numeric value
    bet_amount = await convert_to_numeric(bet_amount)
# Check if the user has sufficient balance for the bet
    user_balance = await update_bank(ctx.author)
    user_bet_balance = await update_bet(ctx.author, 0)
    if bet_amount is None:
        embed = discord.Embed(title="Invalid Bet Amount", description="Please enter a valid bet amount.", color=0xFF0000)
        embed.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=embed)
        return
    if bet_amount <= 0:
        embed = discord.Embed(title="Invalid Bet Amount", description="Please enter a positive bet amount.", color=0xFF0000)
        embed.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=embed)
        return
    if bet_amount > user_bet_balance:
        embed = discord.Embed(title="Insufficient Bet Balance", description="You don't have enough bet balance to place this bet.", color=0xFF0000)
        embed.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=embed)
        return
    # Check if there is a host available
    if not current_hosts:
        await ctx.send("No hosts available. Please wait for a host to start hosting games.")
        return
    # Perform the fire and ice choice
    fire_ice_result = random.choice(['!F', '!I'])
    await asyncio.sleep(2)  # Adding a delay for suspense
# Prompt the opponent to enter their choice
    embed = discord.Embed(title="Fire and Ice", description=f"{opponent.mention}, please enter your choice: `!F` for fire or `!I` for ice.", color=0xffd700)
    embed.timestamp = datetime.datetime.utcnow()
    await ctx.send(embed=embed)
    def check_choice(message):
        return message.author == opponent and message.content.upper() in ['!F', '!I']
    try:
        opponent_choice_message = await client.wait_for('message', check=check_choice)
        opponent_choice = opponent_choice_message.content.upper()
    except asyncio.TimeoutError:
        return
# Determine the winner and adjust bet amounts
    if fire_ice_result == '!F':
        winner = ctx.author if opponent_choice == '!I' else opponent
    else:
        winner = ctx.author if opponent_choice == '!F' else opponent
# Calculate the total winnings
    total_winnings = bet_amount * 1.9
# Update winner's bet amount
    winner_bet_amount = await update_bet(winner, total_winnings)
# Calculate loser's loss
    loser_loss = bet_amount * 1.9
# Update loser's bet amount
    loser_bet_amount = await update_bet(ctx.author if winner == opponent else opponent, -loser_loss)
# Transfer 0.1 times the winnings to the host
    host_commission = total_winnings * 0.1
    await update_host_balance(host_commission)
# Format the bet amount with suffixes
    formatted_bet_amount = format_bet_amount(bet_amount)
# Send the result with an embed
    embed_result = discord.Embed(title="Fire and Ice Result", color=0x00ff00)
    embed_result.add_field(name="Result", value=f"The result is {fire_ice_result}.", inline=False)
    embed_result.add_field(name="Winner", value=f"{winner.mention} wins {formatted_bet_amount} RS3!", inline=False)
    embed_result.timestamp = datetime.datetime.utcnow()
    await ctx.send(embed=embed_result)

#The Yes or No command which provides code for game functionality !yesno !Y or !N @username 1m or 5b for example. 
@client.command(aliases=['Y', 'N'])
async def yesno(ctx, choice: str, opponent: discord.Member, bet_amount: str):
    # Convert bet amount to numeric value
    bet_amount = await convert_to_numeric(bet_amount)
# Check if the user has sufficient balance for the bet
    user_balance = await update_bank(ctx.author)
    user_bet_balance = await update_bet(ctx.author, 0)
    if bet_amount is None:
        embed = discord.Embed(title="Invalid Bet Amount", description="Please enter a valid bet amount.", color=0xFF0000)
        embed.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=embed)
        return
    if bet_amount <= 0:
        embed = discord.Embed(title="Invalid Bet Amount", description="Please enter a positive bet amount.", color=0xFF0000)
        embed.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=embed)
        return
    if bet_amount > user_bet_balance:
        embed = discord.Embed(title="Insufficient Bet Balance", description="You don't have enough bet balance to place this bet.", color=0xFF0000)
        embed.timestamp = datetime.datetime.utcnow()
        await ctx.send(embed=embed)
        return
    # Check if there is a host available
    if not current_hosts:
        await ctx.send("No hosts available. Please wait for a host to start hosting games.")
        return
    # Perform the yes or no choice
    yesno_result = random.choice(['YES', 'NO'])
    await asyncio.sleep(2)  # Adding a delay for suspense
# Prompt the opponent to enter their choice
    embed = discord.Embed(title="Opponent Choice", description=f"{opponent.mention}, please enter your choice: `!Y` for Yes or `!N` for No.", color=0xffd700)
    embed.timestamp = datetime.datetime.utcnow()
    await ctx.send(embed=embed)
    def check_choice(message):
        return message.author == opponent and message.content.upper() in ['!Y', '!N']
    try:
        opponent_choice_message = await client.wait_for('message', check=check_choice)
        opponent_choice = opponent_choice_message.content.upper()
    except asyncio.TimeoutError:
        return
# Determine the winner and adjust bet amounts
    if yesno_result == 'YES':
        winner = ctx.author if opponent_choice == '!Y' else opponent
    else:
        winner = ctx.author if opponent_choice == '!N' else opponent
# Calculate the total winnings
    total_winnings = bet_amount * 1.9
# Update winner's bet amount
    winner_bet_amount = await update_bet(winner, total_winnings)
# Calculate loser's loss
    loser_loss = bet_amount * 1.9
# Update loser's bet amount
    loser_bet_amount = await update_bet(ctx.author if winner == opponent else opponent, -loser_loss)
# Transfer 0.1 times the winnings to the host
    host_commission = total_winnings * 0.1
    await update_host_balance(host_commission)
# Format the bet amount with suffixes
    formatted_bet_amount = format_bet_amount(bet_amount)
# Send the result with an embed
    embed_result = discord.Embed(title="Yes or No Result", color=0x00ff00)
    embed_result.add_field(name="Result", value=f"The result is {yesno_result}.", inline=False)
    embed_result.add_field(name="Winner", value=f"{winner.mention} wins {formatted_bet_amount} RS3!", inline=False)
    embed_result.timestamp = datetime.datetime.utcnow()
    await ctx.send(embed=embed_result)
def parse_bet_amount(amount_str: str) -> int:
    suffixes = {"m": 1000000, "b": 1000000000}
    try:
        amount_str = amount_str.lower()
        suffix = amount_str[-1]

        if suffix in suffixes:
            amount = float(amount_str[:-1]) * suffixes[suffix]
            return int(amount)
        else:
            return int(amount_str)
    except ValueError:
        return None
def format_bet_amount(amount: int) -> str:
    suffixes = {1000000000: "b", 1000000: "m"}
    for suffix, letter in suffixes.items():
        if amount % suffix == 0:
            return str(int(amount / suffix)) + letter
    return str(amount)  # Return as is if no suffix applies

# The `withdraw_bets` command should only work when there is a host available !wb 
@client.command(name='wb')
async def withdraw_bets(ctx, amount):
    try:
        withdrawal_amount = await convert_to_numeric(amount)
# Check if there is at least one host available
        if not await check_host(ctx):
            return
# Check if the user has entered a valid numeric value within the range
        if 50_000_000 <= withdrawal_amount <= 999_000_000_000:
            bet_amount = await get_bet_amount(ctx.author)
            if bet_amount is not None and withdrawal_amount <= bet_amount:
                # Update the bet amount for the user
                await update_bet_amount(ctx.author, -withdrawal_amount)
# Update the user's wallet
                await update_wallet(ctx.author, withdrawal_amount)
# Send withdrawal successful message
                await ctx.send("Withdrawal successful.")
# Abbreviate the withdrawal amount
                abbreviated_amount = abbreviate_amount(withdrawal_amount)
# Create embed
                embed = discord.Embed(
                    title="Withdrawal Information",
                    description=f"Withdrawal of {abbreviated_amount} successfully processed.",
                    color=0x00ff00
                )
                embed.set_footer(text=f"Timestamp: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
# Send embed
                await ctx.send(embed=embed)
            else:
                # Send insufficient bets for withdrawal message
                await ctx.send("Insufficient bets for withdrawal.")
        else:
            # Send invalid withdrawal amount message
            await ctx.send("Withdrawal amount must be between 50 million and 999 billion.")
    except ValueError:
        # Send invalid amount message
        await ctx.send("Invalid amount. Please use a valid numeric value.")
# Function to abbreviate the amount
def abbreviate_amount(amount):
    if amount >= 1_000_000_000:  # Greater than or equal to 1 billion
        return f"{amount // 1_000_000_000}b"
    elif amount >= 1_000_000:  # Greater than or equal to 1 million
        return f"{amount // 1_000_000}m"
    else:
        return str(amount)

async def convert_to_numeric(amount):
    if amount[-1].lower() == 'm':
        return int(float(amount[:-1]) * 1_000_000)
    elif amount[-1].lower() == 'b':
        return int(float(amount[:-1]) * 1_000_000_000)
    else:
        return int(amount)

async def get_bank_data():
    try:
        with open('bank.json', 'r') as f:
            users = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        users = {}

    return users

async def get_bet_data():
    try:
        with open('bets.json', 'r') as f:
            users = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        users = {}

    return users

async def open_account(user):
    users = await get_bank_data()

    if str(user.id) not in users:
        users[str(user.id)] = {'wallet': 0, 'Bet amount': 0}

    with open('bank.json', 'w') as f:
        json.dump(users, f)

async def update_wallet(user, change):
    users = await get_bank_data()

    if str(user.id) not in users:
        users[str(user.id)] = {'wallet': 0, 'Bet amount': 0}

    # Ensure the 'wallet' key is present and initialize it with 0 if not
    users[str(user.id)].setdefault('wallet', 0)

    users[str(user.id)]['wallet'] += change

    with open('bank.json', 'w') as f:
        json.dump(users, f)

    # Return the updated wallet balance
    return users[str(user.id)]['wallet']

async def update_bet_amount(user, change):
    try:
        with open('bets.json', 'r') as f:
            users = json.load(f)
    except FileNotFoundError:
        users = {}

    if str(user.id) not in users:
        users[str(user.id)] = {'Bet amount': 0}

    users[str(user.id)]['Bet amount'] += change

    with open('bets.json', 'w') as f:
        json.dump(users, f)

async def get_bet_amount(user):
    try:
        with open('bets.json', 'r') as f:
            users = json.load(f)
    except FileNotFoundError:
        return None

    return users.get(str(user.id), {}).get('Bet amount', 0)

async def update_host_balance(commission):
    try:
        with open('host.json', 'r') as f:
            host_data = json.load(f)
    except FileNotFoundError:
        host_data = {'host_balance': 0}

    host_data['host_balance'] += commission

    with open('host.json', 'w') as f:
        json.dump(host_data, f)

# Your bot token goes here
client.run("OTUyMzAyMjAwNTIzMjE0ODc4.Yi0CiQ.Zs7Bh18b6VpvMbBnfeJcRzYAS3I")
