"""Small, offline conversation context for Bubble."""
from pathlib import Path
import re

ENGINE = Path("/usr/lib/applecy-chat/llama-cli")
MODEL = ENGINE.with_name("model.gguf")


def clean(text):
    return re.sub(r"<\|[^|]*\|>", "", text).strip()


def prompt(question, history):
    russian = bool(re.search("[а-яё]", question, re.IGNORECASE))
    instruction = (
        "Ты Пузырёк из ApplecY. Поддержи разговор по-русски. Учитывай прошлые реплики. Ответь в 2–4 предложениях."
        if russian else "You are Bubble in ApplecY. Answer accurately in 2–4 spoken sentences."
    )
    messages = [("system", instruction)]
    # Keep the latest exchange intact for short follow-ups. Limit older
    # context so a low-power CPU can still answer within the speech timeout.
    recent = history[-3:]
    for index, (asked, answered) in enumerate(recent):
        latest = index == len(recent) - 1
        if not answered:
            continue
        messages.extend((("user", clean(asked)[:180 if latest else 48]),
                         ("assistant", clean(answered)[-160:] if latest else clean(answered)[:48])))
    messages.append(("user", clean(question)[:180]))
    return "".join(f"<|im_start|>{role}\n{text}<|im_end|>\n" for role, text in messages) + "<|im_start|>assistant\n"


def command(prompt_path):
    # This llama-cli can treat an im_end on a logical batch boundary as
    # the end of generation. Keep the whole prompt together, but retain
    # small physical batches to bound the CPU computation buffers.
    return ("/usr/bin/nice", "-n", "10", str(ENGINE), "--model", str(MODEL),
            "--file", str(prompt_path), "--no-conversation", "--no-display-prompt", "--simple-io",
            "--no-warmup", "--threads", "2", "--ctx-size", "1280", "--batch-size", "1280", "--ubatch-size", "64",
            "--no-escape", "--temp", "0.32", "--repeat-penalty", "1.1", "--n-predict", "124")


def answer(output):
    text = clean(output.partition("[end of text]")[0].partition("<|im_end|>")[0])[:650]
    end = max(text.rfind(mark) for mark in ".!?…")
    return text[:end+1] if end > 12 else text


def normalize(text):
    return " ".join(re.findall(r"[\w-]+", text.casefold().replace("ё", "е"))).removeprefix("пузырек ")


LOW_MOOD = re.compile(
    r"\b(?:(?:плох\w*|паршив\w*|отвратительн\w*|ужасн\w*|так себе|никак\w*) настроение"
    r"|настроение (?:плох\w*|паршив\w*|на нуле|так себе|ужасн\w*|испортилось)"
    r"|(?:нет|никакого) настроения|не в настроении|(?:мне|на душе) (?:очень |так |как-то )?"
    r"(?:плохо|грустно|одиноко|тоскливо|тяжело|тревожно|обидно)"
    r"|я (?:очень |так )?(?:грущу|расстроен[а]?|устал[а]?|переживаю)|все надоело|хочется плакать)\b")


class Dialogue:
    """Short-lived conversation state shared by skills and local inference."""
    def __init__(self):
        self.history = []
        self.pending = None
        self.name = None
        self.recall = 0

    def remember(self, question, reply):
        if not reply.startswith("Твоя фраза была"):
            self.recall = 0
        self.history.append((question, reply))
        del self.history[:-8]

    def respond(self, question):
        text = normalize(question)
        pending, self.pending = self.pending, None
        if text in {"что я тебе сказал", "что я только что написал", "что я тебе писал", "что я говорил", "что я говорила", "что я сказал", "что я сказала",
                    "что я только что сказал", "что я только что сказала", "что я писал",
                    "что я написал", "что я спрашивал", "повтори мою последнюю фразу",
                    "ты помнишь что я сказал", "что я сказал до этого", "а до этого",
                    "о чем мы говорили", "ты помнишь о чем мы говорили"}:
            turns = [q for q, reply in reversed(self.history)
                     if not reply.startswith("Твоя фраза была")]
            self.recall = self.recall + 1 if text == "а до этого" else 0
            self.pending = pending
            if self.recall >= len(turns):
                return "Более ранних фраз я уже не помню." if turns else "Пока это первая фраза в нашем разговоре."
            return f"Твоя фраза была «{turns[self.recall]}»."
        if text in {"повтори", "повтори пожалуйста", "что ты сказал", "повтори свой ответ"}:
            self.pending = pending
            return next((a for _, a in reversed(self.history) if a), "Пока я ничего не говорил.")
        match = re.fullmatch(r"(?:запомни )?(?:меня зовут|мое имя) ([а-яa-z-]{2,30})", text)
        if match:
            self.name = match[1].title()
            return f"Приятно познакомиться, {self.name}! А я Пузырёк. Как у тебя дела?"
        if text in {"как меня зовут", "ты помнишь мое имя", "помнишь как меня зовут"}:
            return f"Тебя зовут {self.name}." if self.name else "А как мне тебя называть?"
        if text.startswith(("открой ", "открыть ", "как открыть ", "проверь ")):
            return None
        if text in {"спасибо", "спасибо тебе", "мне уже лучше", "стало легче", "мне лучше"}:
            return "Рад, что стало полегче." if "спасибо" not in text else "Пожалуйста! Я тут, на рабочем столе."
        if pending and text in {"без советов", "просто послушай", "просто выслушай", "просто выслушай меня"}:
            self.pending = "listen"
            return "Хорошо, без советов. Я слушаю."
        if pending and text in {"нет", "не хочу", "не хочу говорить", "не хочу рассказывать", "давай потом"}:
            return "Хорошо, не буду расспрашивать. Если захочешь поболтать, просто нажми на меня."
        if text in {"отвлеки меня", "отвлечься", "давай отвлечемся", "отвлеки", "хочу отвлечься"}:
            return "Знаешь, почему я не боюсь высоты? Я же Пузырёк. Мне куда страшнее, когда ты открываешь кактус в полном экране."
        if pending and text in {"не знаю", "без причины", "просто так", "не знаю почему", "просто грустно"}:
            self.pending = "choice"
            return "Необязательно сразу понимать причину. Хочешь немного отвлечься или просто выговориться?"
        if pending == "exam" and text in {"да", "давай", "хочу", "как", "что ты посоветуешь", "что делать"}:
            return "Вспомни один вопрос, на котором было сложно. Попробуй ответить без подсказки, потом сверься с конспектом. С какого предмета начнём?"
        if pending and text in {"да", "давай", "хочу", "выговориться", "хочу выговориться", "поговорить"}:
            self.pending = "listen"
            return "Я слушаю. Расскажи, что сегодня задело тебя больше всего?"
        if (pending or LOW_MOOD.search(text)) and re.search(r"\b(поссорил\w*|поругал\w*|ссор\w*)\b", text):
            self.pending = "conflict"
            return "После ссоры бывает тяжело. Хочешь обсудить, как помириться, или пока просто рассказать, что произошло?"
        if pending and re.search(r"\b(экзамен\w*|контрольн\w*|зачет\w*)\b", text) and re.search(
                r"не сдал|провалил|завалил|переживаю|боюсь", text):
            self.pending = "exam"
            return "Экзамен может здорово выбить из колеи. Хочешь вместе прикинуть, как подготовиться?"
        if pending == "conflict" and ("помирить" in text or "написать" in text):
            return "Можно начать так. Мне жаль, что мы поссорились. Я хочу понять, что тебя задело. Давай поговорим, когда оба будем готовы?"
        if (text in {"как поднять настроение", "как мне поднять настроение", "подними мне настроение"}
                or pending and text in {"что делать", "что мне делать", "как быть", "дай совет"}):
            self.pending = "listen"
            return "Давай начнём с малого. Сделай паузу, выпей воды, а потом выбери одно дело, которое сейчас по силам. Что у тебя на уме?"
        asked_about_day = self.history and re.search(
            "как (ты|у тебя дела|проходит твой день)", self.history[-1][1].lower())
        low = (LOW_MOOD.search(text) or text in {"грустно", "тоскливо", "одиноко", "устал", "устала", "все плохо"}
               or (asked_about_day and text in {"плохо", "так себе", "не очень", "паршиво"}))
        if low and not re.search(r"\bне (грустно|плохо|грущу|устал|плохое настроение)\b", text):
            self.pending = "listen"
            if pending:
                return "Похоже, тебе всё ещё нелегко. Хочешь выговориться или немного отвлечься?"
            prefix = f"{self.name}, мне" if self.name else "Мне"
            return f"{prefix} жаль, что тебе сейчас так тяжело. Хочешь рассказать, что случилось?"
        return None
