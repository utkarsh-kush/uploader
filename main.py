import os
import asyncio
import time
from telethon import TelegramClient, events, errors
from telethon.sessions import StringSession
from telethon.network import connection
from telethon.tl.types import DocumentAttributeVideo
import hachoir.metadata
from hachoir.parser import createParser

# --- CONFIGURATION ---
API_ID = 38119685
API_HASH = '3283fa7854b31c7c59b0d62cedf81a46'
BOT_TOKEN = '8749397255:AAGP73Ru0or_AQtUslIo77gLMDE49pNnEjI'
CHANNEL_ID = -1003966330806 
STRING_SESSION = '1BVtsOLgBuxNuG_FpafdUbjNDKZ8xpiM2Mftkgeq-oEPEEofSxGFsoPYiRP6fXWOlEwNTdPjmwnhX2UVg33BjwHALSbwpF9rAjznHqEhdfKffm5xXa8WoS31acdl-Lw2NBwlcHMwq-JFF_uOjp0RT4zGiRdVw-GH7R9KmXh12Mm6zCe7ceq01gpV96LSOH66XOU-k9YRXSfh2kFWhiG5RO6-PcjgSdkiDEiPUl_sShcEGhIB3Gp7nhZp_LXTPM4dbpS3bIG9LO5Pz3aoprm5uR2-O4Qu9KmGjQYEdKzUK_XgJxsjHepuDyh6Wi9V_cQFPjSpD5W9VxgSpgQ_8mo7BJ06nrKrCvTw='

# Connection ko Max Optimize kiya hai
bot = TelegramClient('speed_bot', API_ID, API_HASH, connection=connection.ConnectionTcpFull)
user = TelegramClient(StringSession(STRING_SESSION), API_ID, API_HASH, connection=connection.ConnectionTcpFull)

async def progress_callback(current, total, status_msg, action):
    # Har 5 second mein update (Speed badhane ke liye frequent updates band kiye hain)
    if not hasattr(progress_callback, "last_update") or time.time() - progress_callback.last_update > 5:
        percentage = (current / total) * 100
        cur_mb = round(current / (1024 * 1024), 1)
        tot_mb = round(total / (1024 * 1024), 1)
        try:
            await status_msg.edit(f"🛰 **{action}**\n📊 `{percentage:.1f}%` ({cur_mb}/{tot_mb} MB)\n🔥 **Mode:** `Parallel 5G Turbo`")
            progress_callback.last_update = time.time()
        except: pass

async def process_and_send(chat_id, msg_id, status_msg):
    try:
        msg = await user.get_messages(chat_id, ids=msg_id)
        if not msg or not msg.media: return False

        # Multi-Threaded Download
        temp_path = await user.download_media(
            msg, 
            progress_callback=lambda c, t: progress_callback(c, t, status_msg, "DOWNLOADING")
        )
        
        if temp_path:
            file_path = temp_path
            if temp_path.lower().endswith(".mkv"):
                file_path = temp_path.rsplit('.', 1)[0] + ".mp4"
                os.rename(temp_path, file_path)
            
            # Metadata for Player
            duration, width, height = 0, 0, 0
            try:
                parser = createParser(file_path)
                if parser:
                    with parser:
                        metadata = hachoir.metadata.extractMetadata(parser)
                        if metadata:
                            if metadata.has("duration"): duration = metadata.get("duration").seconds
                            if metadata.has("width"): width = metadata.get("width")
                            if metadata.has("height"): height = metadata.get("height")
            except: pass

            # Fast Upload
            await user.send_file(
                CHANNEL_ID, 
                file_path, 
                caption=msg.text or "",
                supports_streaming=True,
                attributes=[DocumentAttributeVideo(
                    duration=duration, w=width, h=height,
                    supports_streaming=True
                )],
                progress_callback=lambda c, t: progress_callback(c, t, status_msg, "UPLOADING")
            )
            
            if os.path.exists(file_path): os.remove(file_path)
            return True
    except Exception as e:
        print(f"Error: {e}")
        return False

async def main():
    await bot.start(bot_token=BOT_TOKEN)
    await user.start()
    print("🔥 EXTREME SPEED MODE INITIALIZED!")

    @bot.on(events.NewMessage(pattern='/batch'))
    async def batch_handler(event):
        try:
            args = event.text.split(' ')
            link, count = args[1], int(args[2])
            parts = link.split('/')
            start_id = int(parts[-1])
            chat_id = int("-100" + parts[-2]) if "/c/" in link else parts[-2]
            
            p_msg = await event.reply("🏎 `Igniting 5G Engines...`")
            for i in range(count):
                curr_id = start_id + i
                await p_msg.edit(f"📡 `Current: {i+1}/{count} (ID: {curr_id})`")
                await process_and_send(chat_id, curr_id, p_msg)
            await p_msg.edit("✅ `All Lectures Saved at Max Possible Speed!`")
        except Exception as e:
            await event.reply(f"❌ `Error: {e}`")

    @bot.on(events.NewMessage)
    async def single_handler(event):
        if event.text.startswith('/') or "t.me/" not in event.text: return
        s_msg = await event.reply("⚡ `Connecting...`")
        parts = event.text.split('/')
        m_id = int(parts[-1])
        c_id = int("-100" + parts[-2]) if "/c/" in event.text else parts[-2]
        await process_and_send(c_id, m_id, s_msg)
        await s_msg.edit("✅ `Done!`")

    await bot.run_until_disconnected()

asyncio.run(main())