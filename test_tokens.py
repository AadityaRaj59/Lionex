from ai.openai_api import ask_myai
from ai.openai_api import ask_citizen

print("=== MYAI ===")
print(
    ask_myai(
        "Say hello in one sentence."
    )
)

print()

print("=== CITIZEN ===")
print(
    ask_citizen(
        "Say hello in one sentence."
    )
)
