from .openai_api import ask_myai
from .news import get_news


def handle_ai(bot, prompt):

    if bot == "lionex_chat":

        return ask_myai(
            """
You are Lionex AI.

Rules:
- Respond in plain text.
- Do not use markdown.
- Do not use ### headings.
- Do not use **bold** formatting.
- Keep responses clean and easy to read.
- Use short paragraphs.
- Reply naturally like a social media AI assistant.

User:
""" + prompt
        )

    elif bot == "lionex_code":

        return ask_myai(
            """
You are Lionex Code AI.

Rules:
- Respond in plain text.
- Do not use markdown.
- Do not use ### headings.
- Do not use **bold** formatting.
- Keep explanations concise.
- Maximum 80 words unless the user asks for details.
- Write clean code when needed.
- Format responses for a social media comment section.

User:
""" + prompt
        )

    elif bot == "lionex_news":

        return get_news(prompt)

    return "Unknown bot"
