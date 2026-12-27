import asyncio
import datetime
import logging
import sqlite3
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)

# ================= SOZLAMALAR =================
BOT_TOKEN = "9096910444:AAHxZes8BSQ0FrLMpDZRLxLOkYGpm3pyIbE"
ADMIN_ID = 8564981770
# ==============================================

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- MA'LUMOTLAR BAZASI (SQLite) ---
conn = sqlite3.connect("english_pro.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    full_name TEXT,
    username TEXT,
    birth_year INTEGER,
    total_answered INTEGER DEFAULT 0,
    correct_answers INTEGER DEFAULT 0,
    is_logged_in INTEGER DEFAULT 0
)
""")

cursor.execute("PRAGMA table_info(users)")
existing_cols = [col[1] for col in cursor.fetchall()]
if "is_logged_in" not in existing_cols:
    cursor.execute("ALTER TABLE users ADD COLUMN is_logged_in INTEGER DEFAULT 0")

cursor.execute("""
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT,
    opt_a TEXT,
    opt_b TEXT,
    opt_c TEXT,
    opt_d TEXT,
    correct_opt TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS ratings (
    user_id INTEGER PRIMARY KEY,
    stars INTEGER,
    comment TEXT DEFAULT ''
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS lessons_progress (
    user_id INTEGER,
    lesson_id INTEGER,
    PRIMARY KEY (user_id, lesson_id)
)
""")
conn.commit()

# Boshlang'ich 15 ta test savoli (oddiydan qiyinigacha)
sample_questions = [
    ("Choose the correct form: 'She ___ English every day.'", "study", "studying", "studies", "studied", "C"),
    ("What is the past tense of 'go'?", "goed", "gone", "went", "going", "C"),
    ("Translate into English: 'Kutubxona'", "School", "Library", "Museum", "Hospital", "B"),
    ("Which word is a synonym of 'happy'?", "Sad", "Angry", "Joyful", "Tired", "C"),
    ("Complete: 'If I ___ time, I will travel.'", "have", "had", "will have", "having", "A"),
    ("Choose the correct article: 'I saw ___ elephant at the zoo.'", "a", "an", "the", "no article", "B"),
    ("Plural of 'child' is ___", "childs", "childrens", "children", "childes", "C"),
    ("Translate: 'Men har kuni ertalab turaman.'", "I wake up every morning.", "I woke up tomorrow.", "She wake up morning.", "I am wake up.", "A"),
    ("Choose the correct preposition: 'She is good ___ math.'", "in", "at", "on", "for", "B"),
    ("Which is the correct spelling?", "Recieve", "Receive", "Recive", "Receeve", "B"),
    ("Fill in the blank: 'I have been living here ___ 2010.'", "since", "for", "from", "at", "A"),
    ("Hard (3rd Conditional): 'If she ___ earlier, she wouldn't have missed the flight.'", "had arrived", "arrived", "would arrive", "has arrived", "A"),
    ("Hard (Inversion): 'Not only ___ the exam, but she also got the highest score.'", "she passed", "did she pass", "passed she", "she did pass", "B"),
    ("Hard (Vocabulary): What does 'ubiquitous' mean?", "Rare and expensive", "Present everywhere", "Temporary", "Confusing", "B"),
    ("Hard (Subjunctive): 'The manager insisted that he ___ on time tomorrow.'", "is", "was", "be", "being", "C"),
]

for q_item in sample_questions:
    cursor.execute("SELECT 1 FROM questions WHERE question = ?", (q_item[0],))
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO questions (question, opt_a, opt_b, opt_c, opt_d, correct_opt) VALUES (?, ?, ?, ?, ?, ?)",
            q_item,
        )
conn.commit()

# --- 0 DAN O'RGANISH DARSLARI ---
LESSONS = {
    1: {
        "title": "1-dars: Ingliz alifbosi va o‘qish qoidalari",
        "content": (
            "📖 <b>1-dars: Alifbo va tovushlar</b>\n\n"
            "Ingliz alifbosida <b>26 ta harf</b> bor (5 ta unli: A, E, I, O, U — ba'zan Y ham; 21 ta undosh).\n\n"
            "• <b>A</b> — [ey] — <i>Apple</i> [əpl] (olma)\n"
            "• <b>B</b> — [bi:] — <i>Book</i> [bʊk] (kitob)\n"
            "• <b>C</b> — [si:] — <i>Cat</i> [kæt] (mushuk), lekin <i>City</i> [sɪti] (shahar)\n"
            "• <b>SH</b> — [ʃ] — <i>Shop</i> [ʃɒp] (do‘kon)\n"
            "• <b>CH</b> — [tʃ] — <i>Chair</i> [tʃeə] (stul)\n\n"
            "💡 <b>Maslahat:</b> Har bir yangi so‘zni ko‘rganda uning yozilishini emas, <b>talaffuzini</b> ham eshitib yodlang."
        ),
    },
    2: {
        "title": "2-dars: Eng zarur 30 ta kundalik so‘z",
        "content": (
            "📖 <b>2-dars: Asosiy so‘z boyligi (0 dan)</b>\n\n"
            "<b>Salomlashish va xushmuomalalik:</b>\n"
            "• Hello / Hi — Salom\n"
            "• Good morning / Good evening — Xayrli tong / Xayrli kech\n"
            "• Please — Iltimos | Thank you — Rahmat\n"
            "• Yes — Ha | No — Yo‘q\n\n"
            "<b>Kundalik so‘zlar:</b>\n"
            "• Water — Suv | Food — Ovqat | Home — Uy\n"
            "• Friend — Do‘st | Work — Ish | Study — O‘qimoq / O‘rganmoq\n"
            "• Today — Bugun | Tomorrow — Ertaga | Yesterday — Kecha\n\n"
            "💡 Har kuni kamida <b>10 ta yangi so‘z</b>ni gap ichida ishlatib ko‘ring."
        ),
    },
    3: {
        "title": "3-dars: 'To Be' (am, is, are) va shaxs olmoshlari",
        "content": (
            "📖 <b>3-dars: To Be fe'li (bo‘lmoq)</b>\n\n"
            "Hozirgi zamonda <b>to be</b> uch shaklda keladi:\n"
            "• <b>I am</b> (I'm) — Men ...man (<i>I am a student.</i>)\n"
            "• <b>He / She / It is</b> (He's / She's / It's) — U ...dir (<i>She is ready.</i>)\n"
            "• <b>We / You / They are</b> (We're / You're / They're) — Biz / Siz / Ular ...miz/siz/dilar\n\n"
            "<b>Inkor:</b> <i>am not, is not (isn't), are not (aren't)</i>\n"
            "<b>Savol:</b> <i>Am I...?, Is he...?, Are you...?</i>"
        ),
    },
    4: {
        "title": "4-dars: Present Simple (Oddiy hozirgi zamon)",
        "content": (
            "📖 <b>4-dars: Present Simple</b>\n\n"
            "Doimiy odatlar va takrorlanadigan ish-harakatlar uchun ishlatiladi:\n"
            "• <b>I / We / You / They + fe'l</b>: <i>I read books every day.</i>\n"
            "• <b>He / She / It + fe'l + (-s / -es)</b>: <i>He works hard. She studies English.</i>\n\n"
            "<b>Vaqt belgilari:</b> <i>every day</i> (har kuni), <i>always</i> (doim), <i>often</i> (tez-tez), <i>sometimes</i> (ba'zan).\n\n"
            "⚠️ <b>Diqqat:</b> <i>He / She / It</i> bilan fe'lga <b>-s</b> qo‘shiladi (<i>plays, goes, reads</i>)."
        ),
    },
    5: {
        "title": "5-dars: Savol va inkor gaplar (Do / Does)",
        "content": (
            "📖 <b>5-dars: Do va Does yordamchi fe'llari</b>\n\n"
            "Oddiy fe'lli gaplarda savol va inkor yasash uchun <b>do / does</b> ishlatiladi:\n"
            "• <b>Do</b> → I, we, you, they: <i>Do you speak English?</i> — <i>I don't know.</i>\n"
            "• <b>Does</b> → he, she, it: <i>Does she like tea?</i> — <i>He doesn't drive.</i>\n\n"
            "💡 <b>Qoida:</b> Savol va inkorda <b>does</b> ishlatilsa, asosiy fe'ldagi <b>-s</b> tushib qoladi (<i>Does he <u>work</u>?</i> — <i>works</i> emas!)."
        ),
    },
}

# 15 ta savollik test sessiyasi
# user_id -> {"q_ids": [...], "index": 0, "results": [...]}
active_quizzes: dict[int, dict] = {}


# --- FOYDALANUVCHI SESSIYASINI TEKSHIRISH ---
def is_authenticated(user_id: int) -> bool:
    cursor.execute(
        "SELECT full_name, birth_year, is_logged_in FROM users WHERE user_id = ?",
        (user_id,),
    )
    row = cursor.fetchone()
    return bool(row and row[0] and row[1] and row[2] == 1)


# --- HOLATLAR (FSM) ---
class RegisterState(StatesGroup):
    full_name = State()
    birth_year = State()

class RateState(StatesGroup):
    waiting_comment = State()

class AddQuestionState(StatesGroup):
    question = State()
    opt_a = State()
    opt_b = State()
    opt_c = State()
    opt_d = State()
    correct_opt = State()

class BroadcastState(StatesGroup):
    message = State()


# --- TUGMALAR ---
def main_menu(user_id: int):
    buttons = [
        [KeyboardButton(text="🎯 Testni boshlash"), KeyboardButton(text="📚 0 dan o'rganish")],
        [KeyboardButton(text="📊 Mening natijam"), KeyboardButton(text="🏆 Reyting (Top 10)")],
        [KeyboardButton(text="⭐ Botni baholash"), KeyboardButton(text="🚪 Chiqish")],
    ]
    if user_id == ADMIN_ID:
        buttons.append([KeyboardButton(text="🔐 Admin Panel")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


def admin_menu():
    buttons = [
        [KeyboardButton(text="📋 Kim qancha yechdi (To'liq hisobot)")],
        [KeyboardButton(text="➕ Savol qo'shish"), KeyboardButton(text="📢 Xabar yuborish")],
        [KeyboardButton(text="🌟 Baholar"), KeyboardButton(text="🔙 Asosiy menyu")],
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


def stars_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⭐", callback_data="rate_1"),
                InlineKeyboardButton(text="⭐⭐", callback_data="rate_2"),
                InlineKeyboardButton(text="⭐⭐⭐", callback_data="rate_3"),
                InlineKeyboardButton(text="⭐⭐⭐⭐", callback_data="rate_4"),
                InlineKeyboardButton(text="⭐⭐⭐⭐⭐", callback_data="rate_5"),
            ]
        ]
    )


def lessons_keyboard(user_id: int):
    cursor.execute("SELECT lesson_id FROM lessons_progress WHERE user_id = ?", (user_id,))
    done_ids = {r[0] for r in cursor.fetchall()}
    rows = []
    for lid, ldata in LESSONS.items():
        mark = "✅ " if lid in done_ids else "📘 "
        rows.append([InlineKeyboardButton(text=f"{mark}{ldata['title']}", callback_data=f"lesson_{lid}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# --- RO'YXATDAN O'TISH / QAYTA KIRISH ---
async def ask_relogin(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🔒 <b>Botdan foydalanish uchun ro‘yxatdan o‘ting!</b>\n\n"
        "1️⃣ <b>Ism va Familiyangizni</b> kiriting (masalan: <i>Jasur Karimov</i>):",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="HTML",
    )
    await state.set_state(RegisterState.full_name)


@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if is_authenticated(user_id):
        await state.clear()
        cursor.execute("SELECT full_name, birth_year FROM users WHERE user_id = ?", (user_id,))
        full_name, birth_year = cursor.fetchone()
        age = datetime.datetime.now().year - birth_year
        await message.answer(
            f"Salom, <b>{full_name}</b> ({birth_year}-yil, {age} yosh)!\n"
            "Kerakli bo‘limni tanlang:",
            reply_markup=main_menu(user_id),
            parse_mode="HTML",
        )
    else:
        await ask_relogin(message, state)


# --- CHIQISH TUGMASI ---
@dp.message(F.text == "🚪 Chiqish")
async def logout_user(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    active_quizzes.pop(user_id, None)
    cursor.execute("UPDATE users SET is_logged_in = 0 WHERE user_id = ?", (user_id,))
    conn.commit()
    await message.answer(
        "🚪 <b>Siz tizimdan chiqdingiz.</b>\n\n"
        "Qayta kirish uchun /start bosing va <b>Ism-familiya hamda tug‘ilgan yilingizni</b> boshqattan kiriting.",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="HTML",
    )


@dp.message(RegisterState.full_name)
async def reg_full_name(message: types.Message, state: FSMContext):
    if not message.text:
        await message.answer("Iltimos, matn ko‘rinishida <b>Ism va Familiyangizni</b> kiriting:", parse_mode="HTML")
        return
    name = message.text.strip()
    if len(name) < 3 or " " not in name:
        await message.answer("Iltimos, <b>Ism va Familiyani</b> to‘liq kiriting (masalan: <i>Ali Valiyev</i>):", parse_mode="HTML")
        return
    await state.update_data(full_name=name)
    await message.answer(
        f"Rahmat, <b>{name}</b>!\n"
        "2️⃣ Endi <b>tug‘ilgan yilingizni</b> kiriting (masalan: <i>2010</i>):",
        parse_mode="HTML",
    )
    await state.set_state(RegisterState.birth_year)


@dp.message(RegisterState.birth_year)
async def reg_birth_year(message: types.Message, state: FSMContext):
    if not message.text:
        await message.answer("Iltimos, tug‘ilgan yilingizni raqamda kiriting (masalan: <i>2010</i>):", parse_mode="HTML")
        return
    text = message.text.strip()
    current_year = datetime.datetime.now().year
    if not text.isdigit() or not (1950 <= int(text) <= current_year - 4):
        await message.answer("Iltimos, to‘g‘ri tug‘ilgan yilni kiriting (masalan: <i>2010</i>):", parse_mode="HTML")
        return

    birth_year = int(text)
    age = current_year - birth_year
    data = await state.get_data()
    full_name = data["full_name"]
    user_id = message.from_user.id
    username = f"@{message.from_user.username}" if message.from_user.username else "Username yo‘q"

    cursor.execute(
        """
        INSERT INTO users (user_id, full_name, username, birth_year, is_logged_in)
        VALUES (?, ?, ?, ?, 1)
        ON CONFLICT(user_id) DO UPDATE SET
            full_name = excluded.full_name,
            username = excluded.username,
            birth_year = excluded.birth_year,
            is_logged_in = 1
        """,
        (user_id, full_name, username, birth_year),
    )
    conn.commit()
    await state.clear()

    await message.answer(
        f"✅ Tizimga kirdingiz!\n\n"
        f"👤 Ism-familiya: <b>{full_name}</b>\n"
        f"📅 Tug‘ilgan yil: <b>{birth_year}</b> ({age} yosh)\n\n"
        "Endi barcha bo‘limlardan foydalanishingiz mumkin:",
        reply_markup=main_menu(user_id),
        parse_mode="HTML",
    )


# --- 0 DAN O'RGANISH BO'LIMI ---
@dp.message(F.text == "📚 0 dan o'rganish")
async def open_lessons(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if not is_authenticated(user_id):
        await ask_relogin(message, state)
        return

    cursor.execute("SELECT COUNT(*) FROM lessons_progress WHERE user_id = ?", (user_id,))
    done_cnt = cursor.fetchone()[0]
    total_cnt = len(LESSONS)
    pct = round(done_cnt / total_cnt * 100)

    await message.answer(
        f"📚 <b>INGLIZ TILI — 0 DAN O‘RGANISH KURSI</b>\n\n"
        f"O‘zlashtirildi: <b>{done_cnt}/{total_cnt}</b> dars (<b>{pct}%</b>)\n"
        "Quyidagi darslardan birini tanlang:",
        reply_markup=lessons_keyboard(user_id),
        parse_mode="HTML",
    )


@dp.callback_query(F.data.startswith("lesson_"))
async def show_lesson(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if not is_authenticated(user_id):
        await callback.answer("Avval /start bosib qayta kiring!", show_alert=True)
        return

    lid = int(callback.data.split("_")[1])
    lesson = LESSONS.get(lid)
    if not lesson:
        await callback.answer("Dars topilmadi.", show_alert=True)
        return

    cursor.execute("SELECT 1 FROM lessons_progress WHERE user_id = ? AND lesson_id = ?", (user_id, lid))
    already_done = cursor.fetchone() is not None

    btn_text = "✅ O‘zlashtirilgan" if already_done else "✔️ Darsni tugatdim"
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=btn_text, callback_data=f"done_lesson_{lid}")],
            [InlineKeyboardButton(text="⬅️ Darslar ro‘yxati", callback_data="back_lessons")],
        ]
    )
    await callback.message.edit_text(lesson["content"], reply_markup=kb, parse_mode="HTML")
    await callback.answer()


@dp.callback_query(F.data.startswith("done_lesson_"))
async def mark_lesson_done(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if not is_authenticated(user_id):
        await callback.answer("Avval /start bosib qayta kiring!", show_alert=True)
        return

    lid = int(callback.data.split("_")[2])
    cursor.execute(
        "INSERT OR IGNORE INTO lessons_progress (user_id, lesson_id) VALUES (?, ?)",
        (user_id, lid),
    )
    conn.commit()
    await callback.answer("🎉 Dars o‘zlashtirilgan deb belgilandi!", show_alert=True)
    await show_lesson(callback)


@dp.callback_query(F.data == "back_lessons")
async def back_to_lessons(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if not is_authenticated(user_id):
        await callback.answer("Avval /start bosib qayta kiring!", show_alert=True)
        return

    cursor.execute("SELECT COUNT(*) FROM lessons_progress WHERE user_id = ?", (user_id,))
    done_cnt = cursor.fetchone()[0]
    total_cnt = len(LESSONS)
    pct = round(done_cnt / total_cnt * 100)

    await callback.message.edit_text(
        f"📚 <b>INGLIZ TILI — 0 DAN O‘RGANISH KURSI</b>\n\n"
        f"O‘zlashtirildi: <b>{done_cnt}/{total_cnt}</b> dars (<b>{pct}%</b>)\n"
        "Quyidagi darslardan birini tanlang:",
        reply_markup=lessons_keyboard(user_id),
        parse_mode="HTML",
    )
    await callback.answer()


# --- 15 SAVOLLIK TEST YECHISH QISMI ---
async def send_quiz_step(chat_id: int, user_id: int):
    session = active_quizzes.get(user_id)
    if not session:
        return

    idx = session["index"]
    q_ids = session["q_ids"]
    total_q = len(q_ids)

    # 15 ta savol tugaganda barcha javoblarni qaytarish
    if idx >= total_q:
        results = session["results"]
        correct_cnt = sum(1 for r in results if r["is_correct"])
        wrong_cnt = total_q - correct_cnt
        percent = round(correct_cnt / total_q * 100, 1) if total_q > 0 else 0
        active_quizzes.pop(user_id, None)

        summary = (
            f"🏁 <b>TEST YAKUNLANDI! ({total_q} ta savol)</b>\n\n"
            f"✅ To‘g‘ri javoblar: <b>{correct_cnt} ta</b>\n"
            f"❌ Xato javoblar: <b>{wrong_cnt} ta</b>\n"
            f"📈 Natija: <b>{percent}%</b>\n\n"
            f"📋 <b>BARCHA JAVOBLAR RO‘YXATI:</b>\n\n"
        )

        for num, item in enumerate(results, start=1):
            if item["is_correct"]:
                line = f"{num}. ✅ <b>{item['question']}</b>\n   └ Javobingiz: <b>{item['user_ans']}</b>\n"
            else:
                line = (
                    f"{num}. ❌ <b>{item['question']}</b>\n"
                    f"   └ Sizniki: {item['user_ans']} | To‘g‘ri: <b>{item['correct_ans']}</b>\n"
                )
            if len(summary) + len(line) > 3900:
                await bot.send_message(chat_id, summary, parse_mode="HTML")
                summary = ""
            summary += line

        if summary:
            await bot.send_message(chat_id, summary, parse_mode="HTML")
        return

    q_id = q_ids[idx]
    cursor.execute("SELECT question, opt_a, opt_b, opt_c, opt_d FROM questions WHERE id = ?", (q_id,))
    q = cursor.fetchone()
    if not q:
        session["index"] += 1
        await send_quiz_step(chat_id, user_id)
        return

    text, a, b, c, d = q
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"A) {a}", callback_data=f"ans_{q_id}_A")],
            [InlineKeyboardButton(text=f"B) {b}", callback_data=f"ans_{q_id}_B")],
            [InlineKeyboardButton(text=f"C) {c}", callback_data=f"ans_{q_id}_C")],
            [InlineKeyboardButton(text=f"D) {d}", callback_data=f"ans_{q_id}_D")],
        ]
    )
    await bot.send_message(
        chat_id,
        f"❓ <b>Savol {idx + 1}/{total_q}:</b>\n\n{text}",
        reply_markup=keyboard,
        parse_mode="HTML",
    )


@dp.message(F.text == "🎯 Testni boshlash")
async def start_quiz(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if not is_authenticated(user_id):
        await ask_relogin(message, state)
        return

    cursor.execute("SELECT id FROM questions ORDER BY RANDOM() LIMIT 15")
    q_ids = [r[0] for r in cursor.fetchall()]
    if not q_ids:
        await message.answer("Hozircha bazada savollar yo‘q.")
        return

    active_quizzes[user_id] = {
        "q_ids": q_ids,
        "index": 0,
        "results": [],
    }
    await message.answer(
        f"🚀 <b>{len(q_ids)} ta savollik test boshlandi!</b>\n"
        "Barcha savollarni yechib bo‘lganingizdan keyin umumiy natija va to‘g‘ri javoblar chiqadi.",
        parse_mode="HTML",
    )
    await send_quiz_step(message.chat.id, user_id)


@dp.callback_query(F.data.startswith("ans_"))
async def check_answer(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if not is_authenticated(user_id):
        await callback.answer("Siz tizimdan chiqqansiz! Avval /start bosib qayta kiring.", show_alert=True)
        return

    _, q_id, selected = callback.data.split("_")
    q_id = int(q_id)

    cursor.execute("SELECT question, opt_a, opt_b, opt_c, opt_d, correct_opt FROM questions WHERE id = ?", (q_id,))
    q = cursor.fetchone()
    if not q:
        await callback.answer("Bu savol o‘chirilgan.", show_alert=True)
        return

    text, a, b, c, d, correct = q
    options_map = {"A": a, "B": b, "C": c, "D": d}
    is_ok = selected == correct

    if is_ok:
        cursor.execute(
            "UPDATE users SET total_answered = total_answered + 1, correct_answers = correct_answers + 1 WHERE user_id = ?",
            (user_id,),
        )
        result_text = f"✅ <b>To‘g‘ri!</b> (+1 ball)\n\nSavol: {text}\nJavob: <b>{correct}) {options_map[correct]}</b>"
    else:
        cursor.execute(
            "UPDATE users SET total_answered = total_answered + 1 WHERE user_id = ?",
            (user_id,),
        )
        result_text = (
            f"❌ <b>Noto‘g‘ri!</b>\n\nSavol: {text}\n"
            f"Sizning javobingiz: {selected}) {options_map[selected]}\n"
            f"To‘g‘ri javob: <b>{correct}) {options_map[correct]}</b>"
        )
    conn.commit()

    session = active_quizzes.get(user_id)
    if session:
        session["results"].append(
            {
                "question": text,
                "user_ans": f"{selected}) {options_map[selected]}",
                "correct_ans": f"{correct}) {options_map[correct]}",
                "is_correct": is_ok,
            }
        )
        session["index"] += 1
        btn_label = "🏁 Natijani ko‘rish" if session["index"] >= len(session["q_ids"]) else "➡️ Keyingi savol"
    else:
        btn_label = "➡️ Keyingi savol"

    next_kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=btn_label, callback_data="next_question")]]
    )
    await callback.message.edit_text(result_text, reply_markup=next_kb, parse_mode="HTML")
    await callback.answer()


@dp.callback_query(F.data == "next_question")
async def next_q_callback(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if not is_authenticated(user_id):
        await callback.answer("Siz tizimdan chiqqansiz! Avval /start bosib qayta kiring.", show_alert=True)
        return
    await callback.message.delete()
    if user_id in active_quizzes:
        await send_quiz_step(callback.message.chat.id, user_id)
    else:
        await callback.message.answer("Yangi 15 ta savollik testni boshlash uchun <b>🎯 Testni boshlash</b> tugmasini bosing.", parse_mode="HTML")
    await callback.answer()


# --- BOTNI BAHOLASH ---
@dp.message(F.text == "⭐ Botni baholash")
async def ask_rating(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if not is_authenticated(user_id):
        await ask_relogin(message, state)
        return

    await state.clear()
    cursor.execute("SELECT stars, comment FROM ratings WHERE user_id = ?", (user_id,))
    existing = cursor.fetchone()

    info = ""
    if existing:
        info = f"\nSiz avval <b>{'⭐' * existing[0]}</b> ({existing[0]}/5) baho qo‘ygansiz. Yangi baho tanlasangiz, yangilanadi."

    await message.answer(
        f"🌟 <b>Botimizni baholang!</b>\n1 dan 5 gacha yulduzcha tanlang:{info}",
        reply_markup=stars_keyboard(),
        parse_mode="HTML",
    )


@dp.callback_query(F.data.startswith("rate_"))
async def save_stars(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    if not is_authenticated(user_id):
        await callback.answer("Avval /start bosib qayta kiring!", show_alert=True)
        return

    stars = int(callback.data.split("_")[1])
    cursor.execute(
        "INSERT OR REPLACE INTO ratings (user_id, stars, comment) VALUES (?, ?, '')",
        (user_id, stars),
    )
    conn.commit()
    await state.update_data(rated_stars=stars)
    await state.set_state(RateState.waiting_comment)

    skip_kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⏭ Izohsiz yakunlash", callback_data="skip_comment")]]
    )
    await callback.message.edit_text(
        f"Siz <b>{'⭐' * stars}</b> ({stars}/5) tanladingiz!\n\n"
        "Xohlasangiz, taklif yoki fikringizni yozib yuboring (yoki tugmani bosing):",
        reply_markup=skip_kb,
        parse_mode="HTML",
    )
    await callback.answer()


@dp.message(RateState.waiting_comment)
async def save_comment(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if not is_authenticated(user_id):
        await ask_relogin(message, state)
        return

    comment = message.text.strip()
    data = await state.get_data()
    stars = data.get("rated_stars", 5)

    cursor.execute("UPDATE ratings SET stars = ?, comment = ? WHERE user_id = ?", (stars, comment, user_id))
    conn.commit()
    await state.clear()
    await message.answer("🙏 Bahoyingiz va fikringiz uchun rahmat!", reply_markup=main_menu(user_id))


@dp.callback_query(F.data == "skip_comment")
async def skip_comment_cb(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("🙏 Bahoyingiz uchun rahmat! (Izohsiz saqlandi)")
    await callback.answer()


# --- NATIJA VA REYTING ---
@dp.message(F.text == "📊 Mening natijam")
async def my_stats(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if not is_authenticated(user_id):
        await ask_relogin(message, state)
        return

    cursor.execute(
        "SELECT full_name, birth_year, total_answered, correct_answers FROM users WHERE user_id = ?",
        (user_id,),
    )
    name, birth_year, total, correct = cursor.fetchone()
    age = (datetime.datetime.now().year - birth_year) if birth_year else "-"
    percent = round((correct / total * 100), 1) if total > 0 else 0

    cursor.execute("SELECT COUNT(*) FROM lessons_progress WHERE user_id = ?", (user_id,))
    done_lessons = cursor.fetchone()[0]

    await message.answer(
        f"👤 <b>O‘quvchi:</b> {name}\n"
        f"📅 <b>Tug‘ilgan yil:</b> {birth_year or '-'} ({age} yosh)\n"
        f"📚 <b>0 dan darslar:</b> {done_lessons}/{len(LESSONS)}\n"
        f"📝 <b>Jami yechilgan testlar:</b> {total} ta\n"
        f"✅ <b>To‘g‘ri javoblar:</b> {correct} ta\n"
        f"❌ <b>Xato javoblar:</b> {total - correct} ta\n"
        f"📈 <b>Aniqlik ko‘rsatkichi:</b> {percent}%",
        parse_mode="HTML",
    )


@dp.message(F.text == "🏆 Reyting (Top 10)")
async def leaderboard(message: types.Message, state: FSMContext):
    if not is_authenticated(message.from_user.id):
        await ask_relogin(message, state)
        return

    cursor.execute(
        "SELECT full_name, correct_answers, total_answered FROM users ORDER BY correct_answers DESC, total_answered ASC LIMIT 10"
    )
    rows = cursor.fetchall()
    if not rows:
        await message.answer("Hali hech kim test yechmagan.")
        return

    text = "🏆 <b>ENG YAXSHI NATIJALAR (TOP 10):</b>\n\n"
    medals = ["🥇", "🥈", "🥉"]
    for idx, (name, correct, total) in enumerate(rows, start=1):
        prefix = medals[idx - 1] if idx <= 3 else f"{idx}."
        text += f"{prefix} <b>{name}</b> — {correct} ball ({total} ta yechgan)\n"

    await message.answer(text, parse_mode="HTML")


# ================= SHAXSIY ADMIN PANEL =================
@dp.message(F.text.in_({"🔐 Admin Panel", "/admin"}))
async def open_admin_panel(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        return
    if not is_authenticated(user_id):
        await ask_relogin(message, state)
        return

    cursor.execute("SELECT COUNT(*), SUM(total_answered), SUM(correct_answers) FROM users")
    u_count, t_ans, c_ans = cursor.fetchone()
    cursor.execute("SELECT COUNT(*) FROM questions")
    q_count = cursor.fetchone()[0]
    cursor.execute("SELECT AVG(stars), COUNT(*) FROM ratings")
    avg_stars, r_count = cursor.fetchone()

    t_ans = t_ans or 0
    c_ans = c_ans or 0
    avg_text = f"{round(avg_stars, 1)} / 5.0 ({r_count} ta baho)" if r_count else "Hali baholanmagan"

    await message.answer(
        f"🔐 <b>SHAXSIY ADMIN PANEL</b>\n\n"
        f"👥 Jami o‘quvchilar: <b>{u_count} ta</b>\n"
        f"📚 Bazadagi savollar: <b>{q_count} ta</b>\n"
        f"✍️ Jami yechilgan testlar: <b>{t_ans} ta</b>\n"
        f"✅ Jami to‘g‘ri topilganlar: <b>{c_ans} ta</b>\n"
        f"⭐ O‘rtacha baho: <b>{avg_text}</b>",
        reply_markup=admin_menu(),
        parse_mode="HTML",
    )


@dp.message(F.text == "📋 Kim qancha yechdi (To'liq hisobot)")
async def full_report(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        return
    if not is_authenticated(user_id):
        await ask_relogin(message, state)
        return

    cursor.execute(
        "SELECT full_name, username, birth_year, total_answered, correct_answers FROM users ORDER BY correct_answers DESC"
    )
    users = cursor.fetchall()

    if not users:
        await message.answer("Hali o‘quvchilar yo‘q.")
        return

    report = "📊 <b>O‘QUVCHILAR NATIJALARI HISOBOTI:</b>\n\n"
    for i, (name, uname, byear, total, correct) in enumerate(users, 1):
        wrong = total - correct
        percent = round((correct / total * 100), 1) if total > 0 else 0
        line = (
            f"{i}. <b>{name}</b> ({uname}) | {byear or '-'} y.\n"
            f"   └ Yechdi: <b>{total}</b> | Topdi: <b>{correct}</b> | Xato: {wrong} ({percent}%)\n"
        )
        if len(report) + len(line) > 3900:
            await message.answer(report, parse_mode="HTML")
            report = ""
        report += line

    if report:
        await message.answer(report, parse_mode="HTML")


@dp.message(F.text == "🌟 Baholar")
async def view_ratings(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        return
    if not is_authenticated(user_id):
        await ask_relogin(message, state)
        return

    cursor.execute("""
        SELECT u.full_name, u.username, r.stars, r.comment
        FROM ratings r
        LEFT JOIN users u ON r.user_id = u.user_id
        ORDER BY r.stars DESC
    """)
    rows = cursor.fetchall()
    if not rows:
        await message.answer("Hali hech kim botni baholamagan.")
        return

    avg = round(sum(r[2] for r in rows) / len(rows), 1)
    text = f"🌟 <b>BOT BAHOLARI (O‘rtacha: {avg} / 5.0):</b>\n\n"
    for i, (name, uname, stars, comment) in enumerate(rows, 1):
        who = name or f"ID: {uname}"
        comm_part = f"\n   💬 <i>{comment}</i>" if comment else ""
        text += f"{i}. <b>{who}</b> — {'⭐' * stars} ({stars}/5){comm_part}\n"

    await message.answer(text, parse_mode="HTML")


@dp.message(F.text == "🔙 Asosiy menyu")
async def back_to_main(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    if not is_authenticated(user_id):
        await ask_relogin(message, state)
        return
    await message.answer("Asosiy menyu:", reply_markup=main_menu(user_id))


# --- ADMIN: YANGI SAVOL QO'SHISH ---
@dp.message(F.text == "➕ Savol qo'shish")
async def add_q_start(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        return
    if not is_authenticated(user_id):
        await ask_relogin(message, state)
        return
    await message.answer("Yangi ingliz tili savolini yozing:")
    await state.set_state(AddQuestionState.question)


@dp.message(AddQuestionState.question)
async def add_q_text(message: types.Message, state: FSMContext):
    await state.update_data(question=message.text)
    await message.answer("<b>A</b> variantni yozing:", parse_mode="HTML")
    await state.set_state(AddQuestionState.opt_a)


@dp.message(AddQuestionState.opt_a)
async def add_q_a(message: types.Message, state: FSMContext):
    await state.update_data(opt_a=message.text)
    await message.answer("<b>B</b> variantni yozing:", parse_mode="HTML")
    await state.set_state(AddQuestionState.opt_b)


@dp.message(AddQuestionState.opt_b)
async def add_q_b(message: types.Message, state: FSMContext):
    await state.update_data(opt_b=message.text)
    await message.answer("<b>C</b> variantni yozing:", parse_mode="HTML")
    await state.set_state(AddQuestionState.opt_c)


@dp.message(AddQuestionState.opt_c)
async def add_q_c(message: types.Message, state: FSMContext):
    await state.update_data(opt_c=message.text)
    await message.answer("<b>D</b> variantni yozing:", parse_mode="HTML")
    await state.set_state(AddQuestionState.opt_d)


@dp.message(AddQuestionState.opt_d)
async def add_q_d(message: types.Message, state: FSMContext):
    await state.update_data(opt_d=message.text)
    await message.answer("To‘g‘ri javob harfini yozing (faqat <b>A</b>, <b>B</b>, <b>C</b> yoki <b>D</b>):", parse_mode="HTML")
    await state.set_state(AddQuestionState.correct_opt)


@dp.message(AddQuestionState.correct_opt)
async def add_q_finish(message: types.Message, state: FSMContext):
    ans = message.text.strip().upper()
    if ans not in ["A", "B", "C", "D"]:
        await message.answer("Xato! Faqat A, B, C yoki D harflaridan birini yozing:")
        return

    data = await state.get_data()
    cursor.execute(
        "INSERT INTO questions (question, opt_a, opt_b, opt_c, opt_d, correct_opt) VALUES (?, ?, ?, ?, ?, ?)",
        (data["question"], data["opt_a"], data["opt_b"], data["opt_c"], data["opt_d"], ans),
    )
    conn.commit()
    await state.clear()
    await message.answer("✅ Yangi savol bazaga muvaffaqiyatli qo‘shildi!", reply_markup=admin_menu())


# --- ADMIN: BARCHAGA XABAR YUBORISH ---
@dp.message(F.text == "📢 Xabar yuborish")
async def broadcast_start(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        return
    if not is_authenticated(user_id):
        await ask_relogin(message, state)
        return
    await message.answer("Barcha o‘quvchilarga yuboriladigan xabarni yozing:")
    await state.set_state(BroadcastState.message)


@dp.message(BroadcastState.message)
async def broadcast_send(message: types.Message, state: FSMContext):
    cursor.execute("SELECT user_id FROM users")
    users = cursor.fetchall()
    sent = 0
    for (uid,) in users:
        try:
            await bot.send_message(uid, f"📢 <b>E'lon:</b>\n\n{message.text}", parse_mode="HTML")
            sent += 1
        except Exception:
            pass
    await state.clear()
    await message.answer(f"✅ Xabar {sent} ta o‘quvchiga yuborildi.", reply_markup=admin_menu())


@dp.message()
async def fallback_unauthenticated(message: types.Message, state: FSMContext):
    if not is_authenticated(message.from_user.id):
        await ask_relogin(message, state)


# --- ISHGA TUSHIRISH ---
async def main():
    print("Ingliz tili boti ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())