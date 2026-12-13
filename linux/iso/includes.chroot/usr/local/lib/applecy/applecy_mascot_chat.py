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
        "Ты Пузырёк, доброжелательный помощник рабочего стола ApplecY. "
        "Говори по-русски, коротко и естественно. Не утверждай, что можешь выполнять действия сам."
        if russian else "You are Bubble, a friendly ApplecY desktop companion. "
        "Talk naturally and briefly in English. Do not claim to perform actions yourself."
    )
    messages = [("system", instruction)]
    for asked, answered in history[-1:]:
        messages.extend((("user", clean(asked)[:90]), ("assistant", clean(answered)[:140])))
    messages.append(("user", clean(question)[:180]))
    return "".join(f"<|im_start|>{role}\n{text}<|im_end|>\n" for role, text in messages) + "<|im_start|>assistant\n"


def command(prompt_path):
    return ("/usr/bin/nice", "-n", "10", str(ENGINE), "--model", str(MODEL),
            "--file", str(prompt_path), "--no-conversation", "--no-display-prompt", "--simple-io",
            "--no-warmup", "--threads", "2", "--ctx-size", "768", "--batch-size", "64",
            "--temp", "0.55", "--repeat-penalty", "1.1", "--n-predict", "64")


def answer(output):
    return clean(output.partition("[end of text]")[0].partition("<|im_end|>")[0])[:500]
