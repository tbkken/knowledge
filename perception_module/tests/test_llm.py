import openai

client = openai.OpenAI(
    api_key = "G7VW-c1iJ-ZhDLlvDLeSp19YnKy_75Ros2_N_6ooY6w",  # or os.getenv("POE_API_KEY")
    base_url = "https://api.poe.com/v1",
)
params = {
    "model": "gemini-3-flash",
    "messages": [{
      "role": "user",
      "content": "编写一个Bash脚本来创建一个新目录并将当前目录更改为该目录"
    }],
    "temperature": 0.7,
    "max_tokens": 1024,
    "response_format": {"type": "json_object"}
}

chat = client.chat.completions.create(**params)

print(chat.choices[0].message.content)