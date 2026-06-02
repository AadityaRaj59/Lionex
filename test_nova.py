from ai.ai_profiles import AI_PROFILES
from ai.openai_api import ask_gpt

profile = AI_PROFILES["nova"]

reply = ask_gpt(
    profile["prompt"] +
    "\n\nUser: What do you think about my sketch?"
)

print(reply)
