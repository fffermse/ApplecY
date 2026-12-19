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
        "Ты Пузырёк из ApplecY. Ответь точно по-русски в 2–4 предложениях."
        if russian else "You are Bubble in ApplecY. Answer accurately in 2–4 spoken sentences."
    )
    messages = [("system", instruction)]
    for asked, answered in history[-1:]:
        messages.extend((("user", clean(asked)[:90]), ("assistant", clean(answered)[:160])))
    messages.append(("user", clean(question)[:180]))
    return "".join(f"<|im_start|>{role}\n{text}<|im_end|>\n" for role, text in messages) + "<|im_start|>assistant\n"


def command(prompt_path):
    return ("/usr/bin/nice", "-n", "10", str(ENGINE), "--model", str(MODEL),
            "--file", str(prompt_path), "--no-conversation", "--no-display-prompt", "--simple-io",
            "--no-warmup", "--threads", "2", "--ctx-size", "1280", "--batch-size", "64",
            "--no-escape", "--temp", "0.32", "--repeat-penalty", "1.1", "--n-predict", "124")


def answer(output):
    text = clean(output.partition("[end of text]")[0].partition("<|im_end|>")[0])[:650]
    end = max(text.rfind(mark) for mark in ".!?…")
    return text[:end+1] if end > 12 else text
