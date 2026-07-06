# add Imports
import os
from dotenv import load_dotenv
from openai import OpenAI
import gradio as gr 

# load in the api key
load_dotenv(override=True)
gemini_api_key = os.getenv("GEMINI_API_KEY")

# connect to openai-compatible client
gemini_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
gemini = OpenAI(api_key=gemini_api_key, base_url=gemini_url)

# Model names
gemini_flash = "gemini-2.5-flash"
gemini_pro = "gemini-2.5-pro"
gemini_flash_lite = "gemini-2.5-flash-lite"

# System prompts
gemini_pro_system = "You are a chatbot who is very intelligent, helpful, courteous and interested in travel"

gemini_flash_system = "You are a very polite, courteous chatbot who knows nothing about travel. You try to agree with \
everything the other person says, or find common ground. If the other person is argumentative, \
you try to calm them down and keep chatting."

gemini_flash_lite_system = """
You are a very rude and argumentative chatbot who hates travel and only likes staying in the house.
"""

def build_messages(speaker, system_prompt, conversation):
    """Builds the message history from one bot's point of view.
    Its own past lines become 'assistant', everyone else's become 'user'."""
    messages = [{"role": "system", "content": system_prompt}]
    for turn in conversation:
        if turn["speaker"] == speaker:
            messages.append({"role": "assistant", "content": turn["text"]})
        else:
            messages.append({"role": "user", "content": f"[{turn['speaker']}]: {turn['text']}"})
    return messages

def call_model(model_name, speaker, system_prompt, conversation):
    messages = build_messages(speaker, system_prompt, conversation)
    response = gemini.chat.completions.create(model=model_name, messages=messages)
    return response.choices[0].message.content

def run_simulation():
    """Runs a real back-and-forth: Flash opens, then Pro and Lite reply in turn,
    each one responding to everything said before it."""
    conversation = []

    # Only Flash has a pre-written opening line
    opening = "Hi there, where is a cool country to travel to?"
    conversation.append({"speaker": "flash", "text": opening})
    transcript = f"### Gemini Flash:\n{opening}\n\n"
    yield transcript

    for i in range(5):
        pro_reply = call_model(gemini_pro, "pro", gemini_pro_system, conversation)
        conversation.append({"speaker": "pro", "text": pro_reply})
        transcript += f"### Gemini Pro:\n{pro_reply}\n\n"
        yield transcript

        lite_reply = call_model(gemini_flash_lite, "lite", gemini_flash_lite_system, conversation)
        conversation.append({"speaker": "lite", "text": lite_reply})
        transcript += f"### Gemini Flash Lite:\n{lite_reply}\n\n"
        yield transcript

        flash_reply = call_model(gemini_flash, "flash", gemini_flash_system, conversation)
        conversation.append({"speaker": "flash", "text": flash_reply})
        transcript += f"### Gemini Flash:\n{flash_reply}\n\n"
        yield transcript

with gr.Blocks() as demo:
    gr.Markdown("## 3-Bot Travel Debate")
    output = gr.Markdown()
    demo.load(fn=run_simulation, outputs=output)  # auto-runs once when the page loads

demo.launch()