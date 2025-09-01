import tls_client, random, json, websocket, time, os, time, bs4, sys, console, re
from bs4 import BeautifulSoup
import discord
from datetime import datetime
import pytz
from discord.ui import Button, View
from discord.ext import commands, tasks
from discord import app_commands
from discord.ext.commands import has_role, has_any_role
import asyncio
from tls_client import exceptions as tls_exceptions

def save(list,filename):
    with open(filename, 'w') as file:
        json.dump(list, file)

def load(filename):
    if os.path.exists(filename):  
        with open(filename, 'r') as file:
            return json.load(file) 

GUILD_ID = discord.Object(id=)
streamers = load('streamerLiveList.json')
bancheckstreamers = load('banCheckList.json')
banned = load('currentlyBannedList.json')
streamersPic = load('streamerPictures.json')
streamerNames = load('streamerNames.json')

class Client(commands.Bot):
    async def on_ready(self):
        print(f'Logged on as {self.user}!')
        guild = discord.Object(id=)
        synced = await self.tree.sync(guild=guild)
        print('Bot is Running')
        asyncio.create_task(restart_bot())

async def fetch_data_tls(url):
    """Runs tls_client request in a separate thread to avoid blocking."""
    
    def fetch():
        
        session = tls_client.Session(client_identifier="chrome_109")
        session.headers.update = {
    "Accept-Encoding": "gzip, deflate, br, zstd",
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "Host": "kick.com",
    "Origin": "https://kick.com",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
}
        try:
            response = session.get(url)
            return response
        finally:
            session.close()

    return await asyncio.to_thread(fetch)


intents = discord.Intents.default()
intents.message_content = True
client = Client(command_prefix="!", intents=intents)

@client.tree.command(name="live", description="Check who is live",guild=GUILD_ID)
async def live(interaction: discord.Interaction):
    await interaction.response.defer()
    view = View()
    embed = discord.Embed(title=" Getting an Updated list", color=0x0e701)
    message = await interaction.followup.send(embed=embed, view=view)
    
    session = tls_client.Session(client_identifier="chrome_109")  # Emulates Chrome v109 by default
    view = View()
    viewers = 0
    value = ""
    theList = []
    totalViewers = 0
    for item in streamers:
        #response = session.get("https://kick.com/api/v2/channels/"+item+"/livestream")
        response = await fetch_data_tls("https://kick.com/api/v2/channels/"+item+"/livestream")
        while response.status_code == 403:
            response = await fetch_data_tls("https://kick.com/api/v2/channels/"+item+"/livestream")
            print("Retrying")
        if response.status_code == 200:
            data = response.json()
            if data['data'] == None:
                pass
            else:
                viewers = data['data']['viewers']
                category = data['data']['category']['name']
                totalViewers += data['data']['viewers']
                url = "https://kick.com/"+item
                theList.append({
                    "name": streamerNames[item],
                    "viewers": viewers,
                    "category": category,
                    "url": url
                })
                theList.sort(key=lambda x: x['viewers'], reverse=True)
        embed = discord.Embed(title=f"Total Viewers: {totalViewers}", color=0x0e701)
    for data in theList:
        embed.add_field(name=" ", value=f"[**{data['name']}** - {data['category']} - {data['viewers']} Viewers]({data['url']}) ",inline=False)
    await message.edit(embed=embed, view=view)    

@client.tree.command(name="live_radar_add", description="Add someone to the live radar",guild=GUILD_ID)
async def liveradaradd(interaction: discord.Interaction,name:str):
    
    session = tls_client.Session(
        client_identifier="chrome_109")  
    embed = discord.Embed(title=" Waiting ", color=0x0e701)
    name = name.lower()
    view = View()
    await interaction.response.defer()
    message = await interaction.followup.send(embed=embed, view=view)
    response = session.get("https://kick.com/api/v2/channels/"+name)
    if response.status_code == 200:
        data = response.json()
        username = name
        if username in streamers:
            embed = discord.Embed(title="Job Complete", color=0x0e701)
            embed.add_field(name=" ", value=f"{streamerNames[name]} is already on the live radar",inline=False)
        else:
            streamers.append(username)
            save(streamers,'streamerLiveList.json')
            streamerNames[name] = data['user']['username']
            save(streamerNames,'streamerNames.json')
            embed = discord.Embed(title="Job Complete", color=0x0e701)
            embed.add_field(name=" ", value=f"{streamerNames[name]} is now on the live radar",inline=False)

    else:
        username = name
        streamers.append(username)
        save(streamers,'streamerLiveList.json')
        embed = discord.Embed(title="Job Failed", color=0x0e701)
        embed.add_field(name=" ", value=f"{username} was not found (Could be banned at the moment) added anyway but name may display incorrectly",inline=False)
    await message.edit(embed=embed, view=view) 

@client.tree.command(name="live_radar_remove", description="Remove someone from the live radar",guild=GUILD_ID)
async def liveradarremove(interaction: discord.Interaction,name:str):
    
    session = tls_client.Session(
        client_identifier="chrome_109")  
    embed = discord.Embed(title=" Waiting ", color=0x0e701)
    name = name.lower()
    view = View()
    await interaction.response.defer()
    message = await interaction.followup.send(embed=embed, view=view)
    if name in streamers:
        streamers.remove(name)
        save(streamers,'streamerLiveList.json')
        embed = discord.Embed(title="Job Complete", color=0x0e701)
        embed.add_field(name=" ", value=f"{streamerNames[name]} is now off the radar",inline=False)
        await message.edit(embed=embed, view=view)
    else:
        embed = discord.Embed(title="Job Complete", color=0x0e701)
        embed.add_field(name=" ", value=f"{item} could not be found on the radar",inline=False)
        await message.edit(embed=embed, view=view)

@client.tree.command(name="ban_radar_add", description="Add someone to the ban radar",guild=GUILD_ID)
async def banradaradd(interaction: discord.Interaction,name:str):
    
    session = tls_client.Session(
        client_identifier="chrome_109")  
    embed = discord.Embed(title=" Waiting ", color=0x0e701)
    name = name.lower()
    view = View()
    await interaction.response.defer()
    message = await interaction.followup.send(embed=embed, view=view)
    response = session.get("https://kick.com/api/v2/channels/"+name)
    if response.status_code == 200:
        data = response.json()
        username = name
        if username in bancheckstreamers:
            embed = discord.Embed(title="Job Complete", color=0x0e701)
            embed.add_field(name=" ", value=f"{streamerNames[name]} is already on the radar",inline=False)
        else:
            bancheckstreamers.append(username)
            save(bancheckstreamers,'banCheckList.json')
            streamerNames[name] = data['user']['username']
            save(streamerNames,'streamerNames.json')
            embed = discord.Embed(title="Job Complete", color=0x0e701)
            embed.add_field(name=" ", value=f"{streamerNames[name]} is now on the ban radar",inline=False)
    else:
        username = name
        bancheckstreamers.append(username)
        save(bancheckstreamers,'banCheckList.json')
        banned.append(username)
        save(banned,'currentlyBannedList.json')
        embed = discord.Embed(title="Job Completed", color=0x0e701)
        embed.add_field(name=" ", value=f"{username} was added to the ban radar (I detected them as banned at the moment)",inline=False)
    await message.edit(embed=embed, view=view)    

@client.tree.command(name="ban_radar_remove", description="remove someone to the ban radar",guild=GUILD_ID)
async def banradarremove(interaction: discord.Interaction,name:str):
    
    session = tls_client.Session(
        client_identifier="chrome_109")  
    embed = discord.Embed(title=" Waiting ", color=0x0e701)
    name = name.lower()
    view = View()
    await interaction.response.defer()
    message = await interaction.followup.send(embed=embed, view=view)
    username = name
    if username in bancheckstreamers:
        bancheckstreamers.remove(username)
        save(bancheckstreamers,'banCheckList.json')
        embed = discord.Embed(title="Job Complete", color=0x0e701)
        embed.add_field(name=" ", value=f"{streamerNames[name]} is removed from the ban radar",inline=False)
    else:
        embed = discord.Embed(title="Job Complete", color=0x0e701)
        embed.add_field(name=" ", value=f"{streamerNames[name]} is removed from the ban radar",inline=False)
    await message.edit(embed=embed, view=view)    

@client.tree.command(name="check", description="check someone's status",guild=GUILD_ID)
async def check(interaction: discord.Interaction,name:str):
    
    session = tls_client.Session(
        client_identifier="chrome_109")  
    embed = discord.Embed(title=" Waiting ", color=0x0e701)
    name = name.lower()
    view = View()
    await interaction.response.defer()
    message = await interaction.followup.send(embed=embed, view=view)
    username = name
    embed = discord.Embed(title=f"Streamer Status: {streamerNames[name]}", color=0x0e701)
    

    if username in banned:
        embed.add_field(name=" ", value=f"Banned: :white_check_mark:",inline=True)
    else:
        embed.add_field(name=" ", value=f"Banned: :x:",inline=True)
    
    if username in bancheckstreamers:

        embed.add_field(name=" ", value=f"Ban Radar: :white_check_mark:",inline=False)
        embed.add_field(name=" ", value=f"Live Radar: :white_check_mark:",inline=False)
    await message.edit(embed=embed, view=view)



        

async def restart_bot():
    global rotations
    while True:
        try:
            rotations = 0
            await send_message_loop()
        except Exception as e:
            print(f"Something fucked up: {e}")
            print("Restarting the task in 10 seconds")
            await asyncio.sleep(10)
        else:
            print("Task Completed Restarting")
            await asyncio.sleep(10)

@tasks.loop(seconds=250)  
async def send_message_loop():
    global rotations
    channel = client.get_channel()
    session = tls_client.Session(client_identifier="chrome_109")  


    
    
    try:
        for item in bancheckstreamers:
            await asyncio.sleep(1)

            
            response = await fetch_data_tls("https://kick.com/api/v2/channels/"+item)
            print(item)
            
            while response.status_code == 403:
                await asyncio.sleep(1)
                print("Retrying")
                response = await fetch_data_tls("https://kick.com/api/v2/channels/"+item)
            else:
                if response.status_code == 404:
                    if item not in banned:
                    
                        banned.append(item)
                        save(banned,'currentlyBannedList.json')
                        view = View()
                        now = datetime.utcnow()
                        pst = pytz.timezone("America/Los_Angeles")
                        pst_time = now.replace(tzinfo=pytz.utc).astimezone(pst)
                        formatted_pst_time = pst_time.strftime("%m-%d-%Y %I:%M %p %Z")
                        formatted_time = now.strftime(formatted_pst_time)
                        url = f"https://kick.com/{item}"            
                        embed = discord.Embed(title="**STREAMER BANNED**", color=0x0e701)
                        embed.set_image(url="https://staticg.sportskeeda.com/editor/2023/12/8bae4-17018600853873-1920.jpg")
                        embed.set_thumbnail(url=streamersPic[item])
                        embed.add_field(name=f"{streamerNames[item]} has been banned ",value = f"[{streamerNames[item]}'s profile]({url}) ",inline = False)
                        embed.set_footer(text=formatted_time)
                        await channel.send(embed=embed, view=view)
                if item in banned and response.status_code != 404:
                    data = response.json()
                    banned.remove(item)
                    save(banned,'currentlyBannedList.json')
                    view = View()
                    now = datetime.utcnow()
                    pst = pytz.timezone("America/Los_Angeles")
                    pst_time = now.replace(tzinfo=pytz.utc).astimezone(pst)
                    formatted_pst_time = pst_time.strftime("%m-%d-%Y %I:%M %p %Z")
                    formatted_time = now.strftime(formatted_pst_time)            
                    embed = discord.Embed(title="**STREAMER UNBANNED**", color=0x0e701)
                    url = f"https://kick.com/{item}"
                    if streamersPic[item] == None:
                        streamersPic[item] = data["user"]["profile_pic"]
                        save(streamersPic,"streamerPictures.json")
                    embed.set_thumbnail(url=streamersPic[item]) 
                    embed.add_field(name=f"{streamerNames[item]} has been unbanned ",value = f"[{streamerNames[item]}'s profile]({url}) ",inline = False)
                    embed.set_footer(text=formatted_time)
                    await channel.send(embed=embed, view=view)
    finally:
        session.close()
        
client.run('')