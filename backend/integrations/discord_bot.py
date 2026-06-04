import discord
from django.conf import settings
from chat.rag_chain import RAGChain
import asyncio

class KnowledgeBot(discord.Client):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.rag_chain = RAGChain(retrieval_mode='rag')

    async def on_ready(self):
        print(f'Logged on as {self.user}!')

    async def on_message(self, message):
        # don't respond to ourselves
        if message.author == self.user:
            return

        if self.user in message.mentions or message.content.startswith('!ask'):
            query = message.content.replace(f'<@{self.user.id}>', '').replace('!ask', '').strip()
            
            if not query:
                await message.reply("Please ask a question! For example: `@Bot What is the PTO policy?`")
                return

            # Show typing indicator
            async with message.channel.typing():
                try:
                    # RAG chain is synchronous, so we run it in a thread
                    res = await asyncio.to_thread(self.rag_chain.generate, query)
                    
                    embed = discord.Embed(title="Answer", description=res['answer'], color=0x00cec9)
                    
                    sources = res.get('sources', [])
                    if sources:
                        source_text = ""
                        for i, s in enumerate(sources[:3]): # Top 3 sources
                            doc = s.get('document_title', 'Unknown')
                            page = s.get('page_number', 'N/A')
                            source_text += f"{i+1}. **{doc}** (Page {page})\n"
                        
                        embed.add_field(name="Sources", value=source_text, inline=False)
                        
                    if 'confidence' in res:
                        embed.set_footer(text=f"Confidence: {res['confidence']:.2f} | Time: {res.get('generation_time_ms', 0):.0f}ms")
                        
                    await message.reply(embed=embed)
                    
                except Exception as e:
                    print(f"Error handling discord message: {e}")
                    await message.reply(f"Sorry, I encountered an error while processing your request: {str(e)}")

def run_discord_bot():
    token = getattr(settings, 'DISCORD_BOT_TOKEN', None)
    if not token or token == 'your-discord-bot-token':
        print("DISCORD_BOT_TOKEN not configured.")
        return
        
    intents = discord.Intents.default()
    intents.message_content = True
    client = KnowledgeBot(intents=intents)
    client.run(token)
