import os
import base64
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY"),
)

response = client.images.generate(
    model="black-forest-labs/flux.1-schnell",
    prompt="A futuristic lion made of blue energy, ultra realistic, cinematic lighting, 8k",
    size="1024x1024",
)

image = base64.b64decode(response.data[0].b64_json)

with open("lion.png", "wb") as f:
    f.write(image)

print("✅ Image saved as lion.png")
