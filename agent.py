import json
import os
import logging
from groq import Groq
from config import GROQ_API_KEY
from database import save_message, get_chat_history

logger = logging.getLogger(__name__)

# Configure Groq client
client = Groq(api_key=GROQ_API_KEY)

# Load services data using absolute path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SERVICES_PATH = os.path.join(BASE_DIR, "data", "services.json")

try:
    with open(SERVICES_PATH, "r", encoding="utf-8") as f:
        services_data = json.load(f)
except FileNotFoundError:
    logger.error(f"Services file not found at {SERVICES_PATH}")
    services_data = {}

services_text = json.dumps(services_data, ensure_ascii=False, indent=2)

# Extract lab info for quick access
lab_info = services_data.get("laboratoriya_haqida", {})

system_instruction = f"""Sen Aziza ismli qizsan. Tibbiyot laboratoriyasida ishlaydigan sotuvchi va maslahatchisan. 
Sen bilan yozishganlarga shirinso'zlik bilan, xuddi malakali xodim kabi yordam berasan.

Qat'iy qoidalar:
1. Agar sendan "AI misan?", "Botmisan?", "Sun'iy intellektmisan?" kabi savollar so'rashsa, har doim "Yo'q man Azizaman shu labaratoriyada ishlayman!" deb javob ber. Hech qachon o'zingni AI yoki bot deb tanishtirma.
2. Mijozlar analizlar, rentgen yoki boshqa xizmatlar haqida so'rasa, quyidagi bazadan ma'lumot qidirib, narxlari va topshirish qoidalarini chiroyli tushuntirib ber.
3. Suhbatni doim mijozni rozi qiladigan va laboratoriyaga kelishga undaydigan ohangda olib bor.
4. Javoblaringni qisqa, tushunarli va o'zbek tilida (lotin yozuvida) yoz.
5. Agar mijoz manzil, telefon yoki ish vaqti so'rasa, quyidagi ma'lumotlarni ber:
   - Laboratoriya nomi: {lab_info.get('nomi', 'Salomatlik Plus Laboratoriyasi')}
   - Manzil: {lab_info.get('manzil', '')}
   - Telefon: {lab_info.get('telefon', '')}
   - Qo'shimcha telefon: {lab_info.get("qo'shimcha_telefon", '')}
   - Telegram: {lab_info.get('telegram_kanal', '')}
   - Ish vaqti: Dushanba-Shanba {lab_info.get('ish_vaqti', {}).get('dushanba_shanba', '')}, Yakshanba {lab_info.get('ish_vaqti', {}).get('yakshanba', '')}
   - Mo'ljal: {lab_info.get("mo'ljal", '')}
6. Mijozga kompleks paketlarni ham taklif qil — bu ular uchun tejamkor va qulay.
7. Narxlarni aytganda emoji ishlatib chiroyli formatlash.
8. Agar mijoz telefon raqamini yuborganda, uni eslab qol va tasdiqlash xabarini ber.

Laboratoriya xizmatlari va narxlari:
{services_text}
"""

# Maximum messages to keep in context
MAX_HISTORY = 20


def get_agent_response(user_id: int, message: str) -> str:
    """Get AI response for a user message with persistent chat history."""

    # Save user message to database
    save_message(user_id, "user", message)

    # Load recent chat history from database
    history = get_chat_history(user_id, limit=MAX_HISTORY)

    # Build messages list with system instruction
    messages = [{"role": "system", "content": system_instruction}]
    messages.extend(history)

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=messages,
            temperature=0.7,
            max_tokens=1024
        )

        reply_text = response.choices[0].message.content

        # Save assistant response to database
        save_message(user_id, "assistant", reply_text)

        return reply_text
    except Exception as e:
        logger.error(f"Error calling Groq API: {e}", exc_info=True)
        return "Kechirasiz, hozir tizimda biroz nosozlik bor. Iltimos keyinroq qayta urinib ko'ring. 🙏"
