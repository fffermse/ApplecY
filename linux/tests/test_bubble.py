"""Regression cases for local conversation, independent of GTK and the model."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "iso/includes.chroot/usr/local/lib/applecy"))
from applecy_mascot_chat import Dialogue, prompt


class Conversation(unittest.TestCase):
    def setUp(self):
        self.chat = Dialogue()

    def ask(self, line):
        reply = self.chat.respond(line)
        self.assertTrue(reply)
        self.chat.remember(line, reply)
        return reply

    def test_follow_up(self):
        self.ask("У меня плохое настроение.")
        self.ask("Да")
        self.ask("Из-за ссоры с другом")
        self.assertIn("ссоры с другом", self.ask("Что я сказал?"))
        self.assertIn("«Да»", self.ask("А до этого?"))
        self.assertIn("поссорились", self.ask("Как помириться?"))

    def test_mood_and_name(self):
        self.ask("Меня зовут Ваня")
        self.assertIn("Ваня", self.ask("Пузырёк, мне очень грустно!"))
        self.assertIn("причину", self.ask("Не знаю"))
        self.assertIn("Ваня", self.ask("Как меня зовут?"))
        self.assertIsNone(self.chat.respond("Мне уже не грустно"))
        self.assertIsNone(self.chat.respond("Открой папку"))

    def test_shared_history(self):
        self.chat.remember("Привет", "Как проходит твой день?")
        self.ask("Не очень")
        self.ask("Я провалил экзамен")
        self.assertIn("конспектом", self.ask("Что ты посоветуешь?"))
        context = prompt("Давай", self.chat.history)
        self.assertIn("Не очень", context)
        self.assertIn("провалил экзамен", context)
        self.assertIn("конспектом", context)
        self.assertNotIn("Привет", context)
        for i in range(10):
            self.chat.remember(str(i), "Ответ")
        self.assertEqual(len(self.chat.history), 8)
        self.assertEqual(self.chat.history[0][0], "2")


if __name__ == "__main__":
    unittest.main()
