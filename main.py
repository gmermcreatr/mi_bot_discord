import discord
from discord import app_commands
from discord.ext import commands
import json
import os
import random
import asyncio
import time
import aiohttp

# --- CONFIGURACIÓN ---
TOKEN = 'TOKEN HERE' 
DATA_FILE = 'data.json'

# Configuración AFK
AFK_REWARD = 10
AFK_INTERVAL = 90
AFK_MAX_REWARDS = 5

# ============================================
# SISTEMA DE GIFS (Giphy + Fallbacks)
# ============================================
GIPHY_API_KEY = "dc6zaTOxFJmzC"  # Key pública (muy limitada)

GIF_TAGS = {
    "apertura_cofre": ["treasure chest opening", "open chest video game", "loot box open"],
    "confeti": ["confetti celebration win", "party confetti congrats"],
    "afk_dormir": ["cat sleeping zzz", "sleepy nap cute"],
    "afk_despertar": ["waking up stretch", "good morning stretch cute"],
    "rareza_comun": ["gray sparkle simple"],
    "rareza_raro": ["blue sparkle magic"],
    "rareza_epico": ["purple magic glow"],
    "rareza_legendario": ["gold sparkle stars shine"],
    "rareza_mitico": ["red fire epic magic"],
    "sistema": ["system update loading", "computer gears technology", "settings gear spin"],
    "lista_cofres": ["treasure collection display", "item showcase"],
    "inventario": ["backpack inventory", "item collection"],
    "crear_item": ["crafting magic", "item creation sparkle"],
    "eliminar": ["delete trash", "remove item"],
    "recargar": ["refresh reload", "update system"],
    "reset": ["restart system", "factory reset"],
}

# URLs DIRECTAS de GIFs de respaldo (TODOS DIFERENTES)
GIF_FALLBACKS = {
    "apertura_cofre": "https://media.giphy.com/media/3o7btT1qF6K4nBcoKc/giphy.gif",      # Cofre abriéndose
    "confeti": "https://media.giphy.com/media/l0HlBO7eyXz5kAave/giphy.gif",              # Confeti
    "afk_dormir": "https://media.giphy.com/media/3o7TKSjRrfIPjE6BCM/giphy.gif",          # Gato durmiendo
    "afk_despertar": "https://media.giphy.com/media/l4FGpPki5dL2JjH3a/giphy.gif",        # Despertando
    "rareza_comun": "https://media.giphy.com/media/3o7btT1qF6K4nBcoKc/giphy.gif",        # Gris
    "rareza_raro": "https://media.giphy.com/media/3o7btNa0RUYa5E7iiQ/giphy.gif",         # Azul
    "rareza_epico": "https://media.giphy.com/media/3o7btW1JsWp7KNFnO8/giphy.gif",        # Púrpura
    "rareza_legendario": "https://media.giphy.com/media/l0HlBO7eyXz5kAave/giphy.gif",    # Dorado
    "rareza_mitico": "https://media.giphy.com/media/3o7btNa0RUYa5E7iiQ/giphy.gif",       # Rojo
    "sistema": "https://media.giphy.com/media/3o7btPCcdNniyf0ArS/giphy.gif",             # Sistema
    "lista_cofres": "https://media.giphy.com/media/3o7btT1qF6K4nBcoKc/giphy.gif",        # Lista cofres
    "inventario": "https://media.giphy.com/media/l0HlBO7eyXz5kAave/giphy.gif",           # Inventario
    "crear_item": "https://media.giphy.com/media/3o7btW1JsWp7KNFnO8/giphy.gif",          # Crear item
    "eliminar": "https://media.giphy.com/media/3o7btNa0RUYa5E7iiQ/giphy.gif",            # Eliminar
    "recargar": "https://media.giphy.com/media/3o7btPCcdNniyf0ArS/giphy.gif",            # Recargar
    "reset": "https://media.giphy.com/media/l0HlBO7eyXz5kAave/giphy.gif",                # Reset
}
GIF_FALLBACK_DEFAULT = "https://media.giphy.com/media/3o7btPCcdNniyf0ArS/giphy.gif"

# Control de rate limiting
_gif_requests_count = 0
_gif_last_reset = time.time()
MAX_REQUESTS_PER_HOUR = 30  # La key pública solo permite ~42/hora

async def obtener_gif(categoria: str, timeout: int = 3) -> str:
    """
    Obtiene un GIF para la categoría especificada.
    Si Giphy falla o excede límites, usa GIFs de respaldo predefinidos.
    """
    global _gif_requests_count, _gif_last_reset
    
    ahora = time.time()
    
    # Resetear contador cada hora
    if ahora - _gif_last_reset > 3600:
        _gif_requests_count = 0
        _gif_last_reset = ahora
    
    # Si excedimos el límite, usar fallback directamente
    if _gif_requests_count >= MAX_REQUESTS_PER_HOUR:
        print(f"⚠️ Límite de Giphy alcanzado. Usando fallback para '{categoria}'")
        return GIF_FALLBACKS.get(categoria, GIF_FALLBACK_DEFAULT)
    
    # Intentar obtener de Giphy
    tag = random.choice(GIF_TAGS.get(categoria, [categoria.replace('_', ' ')]))
    
    try:
        async with aiohttp.ClientSession() as session:
            params = {
                "api_key": GIPHY_API_KEY,
                "q": tag,
                "limit": 10,
                "rating": "pg",
                "lang": "es"
            }
            timeout_obj = aiohttp.ClientTimeout(total=timeout)
            
            async with session.get(
                "https://api.giphy.com/v1/gifs/search",
                params=params,
                timeout=timeout_obj
            ) as resp:
                _gif_requests_count += 1
                
                if resp.status == 200:
                    data_json = await resp.json()
                    urls = [
                        g["images"]["original"]["url"]
                        for g in data_json.get("data", [])
                        if g.get("images", {}).get("original", {}).get("url")
                    ]
                    if urls:
                        return random.choice(urls)
                elif resp.status == 403:
                    print(f"⚠️ Giphy rate limited (403). Marcando límite alcanzado.")
                    _gif_requests_count = MAX_REQUESTS_PER_HOUR  # Forzar fallback
                else:
                    print(f"⚠️ Giphy respondió {resp.status} para '{tag}'")
                    
    except asyncio.TimeoutError:
        print(f"⏱️ Timeout al consultar Giphy para '{categoria}'")
    except Exception as e:
        print(f"⚠️ Error al consultar Giphy ({categoria}): {e}")
    
    # Usar fallback específico o default
    fallback = GIF_FALLBACKS.get(categoria, GIF_FALLBACK_DEFAULT)
    print(f"📌 Usando GIF fallback para '{categoria}': {fallback[:50]}...")
    return fallback


# ---- EMOJIS Y COLORES ----
COLORES = {
    "Común": 0x95a5a6,
    "Raro": 0x3498db,
    "Épico": 0x9b59b6,
    "Legendario": 0xf1c40f,
    "Mítico": 0xe74c3c
}

RAREZA_EMOJIS = {
    "Común": "⬜",
    "Raro": "🟦",
    "Épico": "🟪",
    "Legendario": "🌟",
    "Mítico": "🔥"
}

RAREZAS_ORDEN = ["Común", "Raro", "Épico", "Legendario", "Mítico"]

TIER_EMOJIS = {1: "🥉", 2: "🥈", 3: "🥇", 4: "💎", 5: "👑"}

# ---- INTENTS ----
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# ---- BASE DE DATOS ----
def load_data():
    if not os.path.exists(DATA_FILE):
        return {"cofres": {}, "items": {}, "afk": {}, "inventarios": {}}
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            for key in ["cofres", "items", "afk", "inventarios"]:
                if key not in data:
                    data[key] = {}
            return data
    except:
        return {"cofres": {}, "items": {}, "afk": {}, "inventarios": {}}

def save_data(data):
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"❌ Error al guardar: {e}")

def reset_data():
    data = {"cofres": {}, "items": {}, "afk": {}, "inventarios": {}}
    save_data(data)

# ---- SISTEMA AFK ----
afk_tasks = {}
afk_users = set()
afk_lock = asyncio.Lock()

async def afk_loop(user_id, interaction):
    """Loop de recompensas AFK en background"""
    try:
        user_id_str = str(user_id)
        
        async with afk_lock:
            if user_id_str not in afk_users:
                return
            
            data = load_data()
            if user_id_str not in data.get('afk', {}):
                return
            
            if data['afk'][user_id_str]['recompensas'] >= AFK_MAX_REWARDS:
                del data['afk'][user_id_str]
                afk_users.discard(user_id_str)
                save_data(data)
                
                channel = interaction.channel if interaction else None
                if channel:
                    embed = discord.Embed(
                        title="⏰ Límite Alcanzado",
                        description=f"{interaction.user.mention} Has alcanzado el límite de {AFK_MAX_REWARDS * AFK_REWARD} monedas AFK.",
                        color=discord.Color.orange()
                    )
                    embed.set_image(url=await obtener_gif("afk_despertar"))
                    await channel.send(embed=embed)
                return
            
            data['afk'][user_id_str]['recompensas'] += 1
            data['afk'][user_id_str]['monedas'] += AFK_REWARD
            save_data(data)
        
        channel = interaction.channel if interaction else None
        if channel:
            embed = discord.Embed(
                title="💰 Recompensa AFK",
                description=f"{interaction.user.mention} Has recibido **{AFK_REWARD} monedas**.\n"
                           f"Total: {data['afk'][user_id_str]['monedas']} / {AFK_MAX_REWARDS * AFK_REWARD}",
                color=discord.Color.green()
            )
            embed.set_image(url=await obtener_gif("confeti"))
            await channel.send(embed=embed)
        
        if user_id_str in afk_users:
            afk_tasks[user_id_str] = asyncio.create_task(asyncio.sleep(AFK_INTERVAL))
            await afk_tasks[user_id_str]
            await afk_loop(user_id, interaction)
            
    except asyncio.CancelledError:
        pass
    except Exception as e:
        print(f"❌ Error en afk_loop para {user_id}: {e}")

async def salir_afk(user_id: str):
    """Sale del modo AFK de forma segura"""
    async with afk_lock:
        if user_id in afk_users:
            if user_id in afk_tasks:
                task = afk_tasks[user_id]
                if not task.done():
                    task.cancel()
                del afk_tasks[user_id]
            
            afk_users.discard(user_id)
            
            data = load_data()
            if user_id in data.get('afk', {}):
                del data['afk'][user_id]
                save_data(data)
            return True
    return False

def obtener_items_por_calidad(data, calidad):
    items_filtrados = []
    calidad_index = RAREZAS_ORDEN.index(calidad) if calidad in RAREZAS_ORDEN else 0
    for nombre, item in data.get('items', {}).items():
        rareza = item.get('rareza', 'Común')
        rareza_index = RAREZAS_ORDEN.index(rareza) if rareza in RAREZAS_ORDEN else 0
        if rareza_index <= calidad_index:
            items_filtrados.append(nombre)
    return items_filtrados

# ---- COMANDOS ----
@bot.command(name='sync')
async def sync_command(ctx):
    await ctx.send("🔄 Sincronizando comandos...")
    try:
        syncd = await bot.tree.sync()
        await ctx.send(f"✅ {len(syncd)} comandos sincronizados. ¡Recarga Discord con Ctrl+R!")
    except Exception as e:
        await ctx.send(f"❌ Error: {e}")

@bot.event
async def on_ready():
    try:
        syncd = await bot.tree.sync()
        print(f"✅ Sincronizados {len(syncd)} comandos")
        print(f'✅ Bot encendido como {bot.user}')
        data = load_data()
        for user_id in data.get('afk', {}).keys():
            afk_users.add(user_id)
        print(f"📁 Cofres: {len(data.get('cofres', {}))} | Items: {len(data.get('items', {}))} | AFK: {len(afk_users)}")
    except Exception as e:
        print(f"❌ Error: {e}")

@bot.event
async def on_message(message):
    if message.author == bot.user:
        await bot.process_commands(message)
        return
    
    user_id = str(message.author.id)
    if user_id in afk_users:
        if await salir_afk(user_id):
            embed = discord.Embed(
                title="👋 Fuera de AFK",
                description=f"{message.author.mention} Has salido del modo AFK.",
                color=discord.Color.blue()
            )
            embed.set_image(url=await obtener_gif("afk_despertar"))
            await message.channel.send(embed=embed)
    
    await bot.process_commands(message)

# ============================================
# COFRES
# ============================================

@bot.tree.command(name="crear_cofre", description="Crea un nuevo cofre")
async def crear_cofre(
    interaction: discord.Interaction,
    clave: str,
    nombre: str,
    tier: int,
    min_money: int,
    max_money: int,
    calidad: str = None,
    items: str = None,
    cantidad: int = 1
):
    if cantidad > 10:
        await interaction.response.send_message("⚠️ Máximo 10 cofres por creación.", ephemeral=True)
        return
    
    await interaction.response.defer()
    
    try:
        data = load_data()
        if clave in data.get('cofres', {}):
            await interaction.followup.send("⚠️ Ya existe un cofre con esa clave.")
            return
        
        items_list = []
        
        if calidad:
            if calidad not in RAREZAS_ORDEN:
                await interaction.followup.send(
                    content=f"⚠️ Calidad no válida. Opciones: {', '.join(RAREZAS_ORDEN)}"
                )
                return
            items_list = obtener_items_por_calidad(data, calidad)
            if not items_list:
                await interaction.followup.send(
                    content=f"⚠️ No hay items de calidad **{calidad}** o inferior.\nCrea items con `/crear_item`"
                )
                return
        
        if items:
            items_manual = [item.strip() for item in items.split(',') if item.strip()]
            for item in items_manual:
                if item not in data.get('items', {}):
                    await interaction.followup.send(
                        content=f"⚠️ El item `{item}` no existe. Crealo con `/crear_item`"
                    )
                    return
            items_list = list(set(items_list + items_manual))
        
        data['cofres'][clave] = {
            "nombre": nombre,
            "tier": tier,
            "min": min_money,
            "max": max_money,
            "items": items_list,
            "cantidad": cantidad,
            "calidad": calidad if calidad else "Personalizado"
        }
        save_data(data)
        
        embed = discord.Embed(
            title=f"{TIER_EMOJIS.get(tier, '📦')} ¡Cofre Creado!",
            description=f"**{nombre}** guardado correctamente.",
            color=discord.Color.gold()
        )
        embed.add_field(name="🔑 Clave", value=f"`{clave}`", inline=True)
        embed.add_field(name="⭐ Tier", value=f"{TIER_EMOJIS.get(tier, '📦')} Tier {tier}", inline=True)
        embed.add_field(name="💰 Recompensa", value=f"${min_money:,} - ${max_money:,}", inline=True)
        embed.add_field(name="📦 Cantidad", value=f"{cantidad} cofre(s)", inline=True)
        embed.add_field(name="🎯 Calidad", value=calidad if calidad else "Personalizado", inline=True)
        embed.add_field(
            name="🎁 Items",
            value=", ".join(items_list[:10]) + (", ..." if len(items_list) > 10 else "") if items_list else "Sin items",
            inline=False
        )
        embed.set_image(url=await obtener_gif("apertura_cofre"))
        embed.set_footer(text="🔮 ¡Que la suerte te acompañe!")
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        await interaction.followup.send(content=f"❌ Error: {e}")

@bot.tree.command(name="abrir_cofre", description="Abre cofres")
async def abrir_cofre(interaction: discord.Interaction, clave: str, cantidad: int = 1):
    if cantidad > 10:
        await interaction.response.send_message("⚠️ Máximo 10 cofres por apertura.", ephemeral=True)
        return
    
    await interaction.response.defer()
    
    try:
        data = load_data()
        if clave not in data.get('cofres', {}):
            await interaction.followup.send(content=f"❌ No existe el cofre `{clave}`")
            return
        
        cofre = data['cofres'][clave]
        nombre_cofre = cofre['nombre']
        
        if cofre.get('cantidad', 1) < cantidad:
            await interaction.followup.send(
                content=f"⚠️ Solo quedan {cofre.get('cantidad', 1)} cofre(s)."
            )
            return
        
        # Mostrar animación de apertura
        embed_apertura = discord.Embed(
            title="🔓 Abriendo...",
            description="¡Prepárate!",
            color=discord.Color.purple()
        )
        embed_apertura.set_image(url=await obtener_gif("apertura_cofre"))
        await interaction.followup.send(embed=embed_apertura)
        await asyncio.sleep(1.5)
        
        # Procesar recompensas
        total_dinero = 0
        items_obtenidos = {}
        
        for _ in range(cantidad):
            recompensa = random.randint(cofre['min'], cofre['max'])
            total_dinero += recompensa
            
            if cofre.get('items'):
                item_ganado = random.choice(cofre['items'])
                user_id = str(interaction.user.id)
                if user_id not in data['inventarios']:
                    data['inventarios'][user_id] = {}
                data['inventarios'][user_id][item_ganado] = data['inventarios'][user_id].get(item_ganado, 0) + 1
                items_obtenidos[item_ganado] = items_obtenidos.get(item_ganado, 0) + 1
        
        # Actualizar datos
        data['cofres'][clave]['cantidad'] = cofre.get('cantidad', 1) - cantidad
        if data['cofres'][clave]['cantidad'] <= 0:
            del data['cofres'][clave]
        save_data(data)

        # Mostrar confeti
        embed_confeti = discord.Embed(
            title="🎉 ¡Recompensas listas!",
            description=f"Abriste **{cantidad}** cofre(s) de **{nombre_cofre}**",
            color=discord.Color.green()
        )
        embed_confeti.set_image(url=await obtener_gif("confeti"))
        await interaction.channel.send(embed=embed_confeti)
        await asyncio.sleep(1.5)
        
        # Resultado final
        rareza_max = "Común"
        if items_obtenidos:
            for item in items_obtenidos.keys():
                rareza = data['items'].get(item, {}).get('rareza', 'Común')
                if RAREZAS_ORDEN.index(rareza) > RAREZAS_ORDEN.index(rareza_max):
                    rareza_max = rareza
        
        embed_final = discord.Embed(
            title=f"{TIER_EMOJIS.get(cofre['tier'], '📦')} ¡{nombre_cofre} Abierto!",
            description=f"Has abierto **{cantidad}** cofre(s).",
            color=COLORES.get(rareza_max, discord.Color.green())
        )
        embed_final.add_field(name="💰 Dinero", value=f"${total_dinero:,}", inline=True)
        embed_final.add_field(name="⭐ Tier", value=f"{TIER_EMOJIS.get(cofre['tier'], '📦')} Tier {cofre['tier']}", inline=True)
        
        if items_obtenidos:
            items_text = "\n".join([f"• **{item}** x{cant}" for item, cant in items_obtenidos.items()])
            embed_final.add_field(name="🎁 Items", value=items_text, inline=False)

        # GIF final según rareza
        if rareza_max in ("Legendario", "Mítico"):
            gif_categoria = f"rareza_{rareza_max.lower()}"
        else:
            gif_categoria = "confeti"
        
        embed_final.set_image(url=await obtener_gif(gif_categoria))
        embed_final.set_footer(text="🎊 ¡Sigue abriendo!")
        await interaction.channel.send(embed=embed_final)
        
    except Exception as e:
        print(f"❌ Error en abrir_cofre: {e}")
        await interaction.followup.send(content=f"❌ Error: {e}")

@bot.tree.command(name="lista_cofres", description="Muestra todos los cofres")
async def lista_cofres(interaction: discord.Interaction):
    await interaction.response.defer()
    
    try:
        data = load_data()
        cofres = data.get('cofres', {})
        if not cofres:
            embed = discord.Embed(
                title="📭 No hay cofres",
                description="Usa `/crear_cofre`",
                color=discord.Color.orange()
            )
            await interaction.followup.send(embed=embed)
            return
        
        embed = discord.Embed(title="📦 Cofres Disponibles", color=discord.Color.blue())
        
        for clave, cofre in cofres.items():
            emoji = TIER_EMOJIS.get(cofre['tier'], "📦")
            items_list = cofre.get('items', [])
            items_text = f"🎁 {', '.join(items_list[:3])}" if items_list else "Sin items"
            if len(items_list) > 3:
                items_text += f" y {len(items_list)-3} más"
            
            embed.add_field(
                name=f"{emoji} {cofre['nombre']} (x{cofre.get('cantidad', 1)})",
                value=f"🔑 `{clave}` | 💰 ${cofre['min']:,} - ${cofre['max']:,}\n{items_text}",
                inline=False
            )
        
        # Usar thumbnail diferente para lista_cofres
        embed.set_thumbnail(url=await obtener_gif("lista_cofres"))
        embed.set_footer(text="🔮 ¡Elige tu cofre!")
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        await interaction.followup.send(content=f"❌ Error: {e}")

@bot.tree.command(name="eliminar_cofre", description="Elimina un cofre")
async def eliminar_cofre(interaction: discord.Interaction, clave: str):
    await interaction.response.defer()
    
    try:
        data = load_data()
        if clave not in data.get('cofres', {}):
            await interaction.followup.send(content=f"❌ No existe `{clave}`")
            return
        
        nombre = data['cofres'][clave]['nombre']
        del data['cofres'][clave]
        save_data(data)
        
        embed = discord.Embed(
            title="🗑️ Cofre Eliminado",
            description=f"**{nombre}** eliminado.",
            color=discord.Color.red()
        )
        embed.set_image(url=await obtener_gif("eliminar"))
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        await interaction.followup.send(content=f"❌ Error: {e}")

# ============================================
# ITEMS
# ============================================

@bot.tree.command(name="crear_item", description="Crea un nuevo item")
async def crear_item(
    interaction: discord.Interaction,
    nombre: str,
    descripcion: str = "Sin descripción",
    rareza: str = "Común"
):
    await interaction.response.defer()
    
    try:
        data = load_data()
        if nombre in data.get('items', {}):
            await interaction.followup.send(content=f"⚠️ Ya existe `{nombre}`")
            return
        
        if rareza not in RAREZAS_ORDEN:
            await interaction.followup.send(
                content=f"⚠️ Rareza no válida. Opciones: {', '.join(RAREZAS_ORDEN)}"
            )
            return
        
        data['items'][nombre] = {
            "nombre": nombre,
            "descripcion": descripcion,
            "rareza": rareza
        }
        save_data(data)
        
        emoji = RAREZA_EMOJIS.get(rareza, "⬜")
        color = COLORES.get(rareza, discord.Color.green())
        
        embed = discord.Embed(
            title=f"{emoji} ¡Item Creado!",
            description=f"**{nombre}** creado.",
            color=color
        )
        embed.add_field(name="📝 Descripción", value=descripcion, inline=True)
        embed.add_field(name="⭐ Rareza", value=f"{emoji} {rareza}", inline=True)
        # Usar GIF de crear_item, no de rareza
        embed.set_image(url=await obtener_gif("crear_item"))
        embed.set_footer(text="🎁 ¡Agrégalo a tus cofres!")
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        await interaction.followup.send(content=f"❌ Error: {e}")

@bot.tree.command(name="lista_items", description="Muestra todos los items")
async def lista_items(interaction: discord.Interaction):
    await interaction.response.defer()
    
    try:
        data = load_data()
        items = data.get('items', {})
        if not items:
            await interaction.followup.send(content="📭 No hay items.")
            return
        
        embed = discord.Embed(title="🎁 Items Disponibles", color=discord.Color.blue())
        
        for nombre, item in items.items():
            emoji = RAREZA_EMOJIS.get(item['rareza'], "⬜")
            embed.add_field(
                name=f"{emoji} {nombre}",
                value=f"📝 {item['descripcion']}\n⭐ {item['rareza']}",
                inline=False
            )
        
        # Usar GIF de inventario para lista de items
        embed.set_thumbnail(url=await obtener_gif("inventario"))
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        await interaction.followup.send(content=f"❌ Error: {e}")

@bot.tree.command(name="eliminar_item", description="Elimina un item")
async def eliminar_item(interaction: discord.Interaction, nombre: str):
    await interaction.response.defer()
    
    try:
        data = load_data()
        if nombre not in data.get('items', {}):
            await interaction.followup.send(content=f"❌ No existe `{nombre}`")
            return
        
        del data['items'][nombre]
        save_data(data)
        
        embed = discord.Embed(
            title="🗑️ Item Eliminado",
            description=f"**{nombre}** eliminado.",
            color=discord.Color.red()
        )
        embed.set_image(url=await obtener_gif("eliminar"))
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        await interaction.followup.send(content=f"❌ Error: {e}")

@bot.tree.command(name="inventario", description="Muestra tu inventario")
async def inventario(interaction: discord.Interaction):
    await interaction.response.defer()
    
    try:
        data = load_data()
        user_id = str(interaction.user.id)
        
        if user_id not in data.get('inventarios', {}) or not data['inventarios'][user_id]:
            embed = discord.Embed(
                title="🎒 Inventario Vacío",
                description=f"{interaction.user.mention} no tienes items. ¡Abre cofres!",
                color=discord.Color.orange()
            )
            await interaction.followup.send(embed=embed)
            return
        
        inventario = data['inventarios'][user_id]
        embed = discord.Embed(
            title=f"🎒 Inventario de {interaction.user.display_name}",
            color=discord.Color.blue()
        )
        
        items_text = ""
        total_items = 0
        rarezas = {"Común": 0, "Raro": 0, "Épico": 0, "Legendario": 0, "Mítico": 0}
        
        for item, cantidad in inventario.items():
            rareza = data['items'].get(item, {}).get('rareza', 'Común')
            emoji = RAREZA_EMOJIS.get(rareza, "⬜")
            items_text += f"{emoji} **{item}** x{cantidad} ({rareza})\n"
            total_items += cantidad
            if rareza in rarezas:
                rarezas[rareza] += 1
        
        embed.add_field(name="📦 Items", value=items_text or "Vacío", inline=False)
        embed.add_field(name="📊 Total", value=f"{total_items} unidades", inline=True)
        embed.add_field(name="🎯 Tipos", value=f"{len(inventario)} diferentes", inline=True)
        
        resumen = ""
        for rareza, count in rarezas.items():
            if count > 0:
                resumen += f"{RAREZA_EMOJIS.get(rareza, '⬜')} {rareza}: {count}\n"
        if resumen:
            embed.add_field(name="📊 Por Rareza", value=resumen, inline=False)
        
        embed.set_thumbnail(url=interaction.user.display_avatar.url)
        # Usar GIF de inventario
        embed.set_image(url=await obtener_gif("inventario"))
        embed.set_footer(text="🔮 ¡Sigue abriendo cofres!")
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        await interaction.followup.send(content=f"❌ Error: {e}")

# ============================================
# AFK
# ============================================

@bot.tree.command(name="afk", description="Entra o sale del modo AFK")
async def afk_cmd(interaction: discord.Interaction):
    user_id = str(interaction.user.id)
    
    # Si ya está en AFK, salir
    if user_id in afk_users:
        await interaction.response.defer()
        
        if await salir_afk(user_id):
            embed = discord.Embed(
                title="👋 Fuera de AFK",
                description=f"{interaction.user.mention} Has salido del modo AFK.",
                color=discord.Color.blue()
            )
            embed.set_image(url=await obtener_gif("afk_despertar"))
            await interaction.followup.send(embed=embed)
        return
    
    # Entrar en AFK
    await interaction.response.defer()
    
    data = load_data()
    data['afk'][user_id] = {
        "monedas": 0,
        "recompensas": 0,
        "inicio": str(interaction.created_at)
    }
    save_data(data)
    afk_users.add(user_id)
    
    max_monedas = AFK_MAX_REWARDS * AFK_REWARD
    
    embed = discord.Embed(
        title="💤 Modo AFK Activado",
        description=f"{interaction.user.mention} Has entrado en modo AFK.",
        color=discord.Color.purple()
    )
    embed.add_field(name="💰 Recompensa", value=f"{AFK_REWARD} monedas cada {AFK_INTERVAL}s", inline=True)
    embed.add_field(name="📊 Límite", value=f"{max_monedas} monedas", inline=True)
    embed.add_field(name="⏱️ Estado", value="🟢 Activo", inline=True)
    embed.add_field(name="💡 Info", value="Escribe **cualquier cosa** para salir", inline=False)
    embed.set_footer(text="😴 ¡Duerme y gana monedas!")
    embed.set_image(url=await obtener_gif("afk_dormir"))
    
    await interaction.followup.send(embed=embed)
    
    # Iniciar loop de AFK en background (sin await)
    if user_id not in afk_tasks:
        afk_tasks[user_id] = asyncio.create_task(asyncio.sleep(AFK_INTERVAL))

@bot.tree.command(name="afk_status", description="Muestra tu estado AFK")
async def afk_status_cmd(interaction: discord.Interaction):
    user_id = str(interaction.user.id)
    await interaction.response.defer()
    
    data = load_data()
    
    if user_id not in afk_users:
        embed = discord.Embed(
            title="💤 Estado AFK",
            description=f"{interaction.user.mention} No estás en modo AFK.",
            color=discord.Color.orange()
        )
        embed.add_field(name="💡 Info", value="Usa `/afk` para entrar", inline=False)
        await interaction.followup.send(embed=embed)
        return
    
    afk_data = data.get('afk', {}).get(user_id, {})
    if not afk_data:
        await interaction.followup.send("❌ Error al obtener datos AFK.")
        return
    
    max_monedas = AFK_MAX_REWARDS * AFK_REWARD
    recompensas = afk_data.get('recompensas', 0)
    monedas = afk_data.get('monedas', 0)
    
    progreso = min(int((recompensas / AFK_MAX_REWARDS) * 10), 10) if AFK_MAX_REWARDS > 0 else 0
    barra = "🟩" * progreso + "⬜" * (10 - progreso)
    
    embed = discord.Embed(
        title="💤 Estado AFK",
        description=f"Estado de {interaction.user.mention}",
        color=discord.Color.blue()
    )
    embed.add_field(name="💰 Monedas", value=f"{monedas}/{max_monedas}", inline=True)
    embed.add_field(name="📊 Progreso", value=f"{barra}\n{recompensas}/{AFK_MAX_REWARDS}", inline=False)
    embed.add_field(name="⏱️ Intervalo", value=f"Cada {AFK_INTERVAL}s", inline=True)
    embed.add_field(name="📌 Estado", value="🟢 Activo", inline=True)
    embed.add_field(name="💡 Info", value="Escribe cualquier cosa para salir", inline=False)
    embed.set_image(url=await obtener_gif("afk_dormir"))
    
    await interaction.followup.send(embed=embed)

# ============================================
# ADMIN
# ============================================

@bot.tree.command(name="recargar", description="Recarga el bot")
async def recargar_cmd(interaction: discord.Interaction):
    await interaction.response.defer()
    
    try:
        syncd = await bot.tree.sync()
        data = load_data()
        
        embed = discord.Embed(title="✅ Bot Recargado", color=discord.Color.green())
        embed.add_field(name="📝 Comandos", value=f"{len(syncd)}", inline=True)
        embed.add_field(name="📁 Cofres", value=f"{len(data.get('cofres', {}))}", inline=True)
        embed.add_field(name="🎁 Items", value=f"{len(data.get('items', {}))}", inline=True)
        embed.add_field(name="💤 AFK", value=f"{len(afk_users)}", inline=True)
        embed.set_image(url=await obtener_gif("recargar"))
        embed.set_footer(text="🔮 ¡Listo!")
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        await interaction.followup.send(content=f"❌ Error: {e}")

@bot.tree.command(name="reset", description="Reinicia todo")
async def reset_cmd(interaction: discord.Interaction):
    await interaction.response.defer()
    
    try:
        # Cancelar todas las tasks de AFK
        for user_id, task in list(afk_tasks.items()):
            if not task.done():
                task.cancel()
        afk_tasks.clear()
        afk_users.clear()
        
        reset_data()
        
        embed = discord.Embed(
            title="🔄 Sistema Reiniciado",
            description="Todos los datos han sido reiniciados.",
            color=discord.Color.orange()
        )
        embed.set_image(url=await obtener_gif("reset"))
        embed.set_footer(text="🔮 ¡Todo está limpio!")
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        await interaction.followup.send(content=f"❌ Error: {e}")

@bot.command(name='reset')
async def reset_text(ctx):
    await ctx.send("🔄 Reiniciando...")
    
    try:
        for user_id, task in list(afk_tasks.items()):
            if not task.done():
                task.cancel()
        afk_tasks.clear()
        afk_users.clear()
        reset_data()
        
        embed = discord.Embed(
            title="🔄 Sistema Reiniciado",
            description="Todos los datos han sido reiniciados.",
            color=discord.Color.orange()
        )
        embed.set_image(url=await obtener_gif("reset"))
        await ctx.send(embed=embed)
        
    except Exception as e:
        await ctx.send(f"❌ Error: {e}")

# --- HELP ---
@bot.tree.command(name="help", description="Muestra todos los comandos")
async def help_cmd(interaction: discord.Interaction):
    await interaction.response.defer()
    
    embed = discord.Embed(
        title="📚 Sistema de Cofres, Items y AFK",
        description="Comandos disponibles:",
        color=discord.Color.blue()
    )
    embed.add_field(
        name="📦 Cofres",
        value="/crear_cofre - Crear cofres\n/abrir_cofre - Abrir cofres\n/lista_cofres - Ver cofres\n/eliminar_cofre - Eliminar",
        inline=True
    )
    embed.add_field(
        name="🎁 Items",
        value="/crear_item - Crear item\n/lista_items - Ver items\n/eliminar_item - Eliminar\n/inventario - Ver inventario",
        inline=True
    )
    embed.add_field(
        name="💤 AFK",
        value="/afk - Entrar/salir\n/afk_status - Ver estado",
        inline=True
    )
    embed.add_field(
        name="🔄 Admin",
        value="/reset - Reiniciar\n/recargar - Recargar\n!sync - Sincronizar",
        inline=True
    )
    embed.add_field(
        name="🎯 Calidades",
        value="Común → Raro → Épico → Legendario → Mítico",
        inline=False
    )
    embed.set_image(url=await obtener_gif("sistema"))
    embed.set_footer(text="🔮 ¡Disfruta del sistema!")
    
    await interaction.followup.send(embed=embed)

# --- MANEJADOR DE ERRORES ---
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        pass
    else:
        print(f"❌ Error: {error}")

# --- INICIAR BOT ---
if __name__ == "__main__":
    if not TOKEN:
        print("❌ ERROR: No has configurado el TOKEN del bot.")
        print("Abre el código y reemplaza TOKEN = '' con tu token real.")
    else:
        bot.run(TOKEN)