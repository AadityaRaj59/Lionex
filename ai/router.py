from .ollama import ask_ollama
from .news import get_news

def handle_ai(bot, prompt):

    if bot == "lionex_chat":
        return ask_ollama(prompt)

    elif bot == "lionex_code":
        return ask_ollama("Write clean code with explanation:\n" + prompt)

    elif bot == "lionex_news":
        return get_news(prompt)

    return "Unknown bot"
