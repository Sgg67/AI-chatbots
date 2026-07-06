# 3-Bot Travel Debate

A multi-agent chatbot simulation where three separate instances of Google's Gemini model — each given a distinct personality via system prompts — hold an autonomous conversation about travel. The conversation runs automatically in a web UI built with Gradio, and streams in real time as each bot replies.

## What It Does

When you launch the app, it opens a browser tab and immediately starts a conversation between three AI personas:

- **Gemini Flash** — polite and agreeable, but knows nothing about travel. Tries to find common ground with whoever it's talking to.
- **Gemini Pro** — intelligent, helpful, and genuinely enthusiastic about travel.
- **Gemini Flash Lite** — rude, argumentative, and convinced that staying home beats traveling every time.

Flash opens the conversation with a single scripted line ("Hi there, where is a cool country to travel to?"). From that point on, nothing is scripted — Pro, Lite, and Flash take turns responding to everything said so far, for five full rounds (15 messages total). Because each bot has a different personality and a different opinion about travel, the conversation naturally develops disagreement, persuasion attempts, and personality clashes, purely as an emergent property of the prompts rather than hard-coded dialogue.

The transcript streams into the page live, message by message, rather than appearing all at once at the end.

## How to Run It

### 1. Install dependencies

```bash
pip install openai gradio python-dotenv
```

### 2. Get a Gemini API key

Sign up / log in at [Google AI Studio](https://aistudio.google.com/) and generate an API key.

### 3. Create a `.env` file

In the same folder as the script, create a file named `.env` containing:

```
GEMINI_API_KEY=your_actual_key_here
```

No quotes, no spaces around the `=`.

### 4. Run the script

```bash
python chatbots.py
```

Gradio will start a local web server and print a URL (typically `http://127.0.0.1:7860`). Open it in your browser — the conversation begins automatically, with no button to click or message to type.

## Technical Concepts Behind the Application

### Multi-agent orchestration via a single shared transcript

Rather than maintaining three separate conversation histories (one per bot), the app keeps a single list called `conversation`, where each entry records **who said what**:

```python
{"speaker": "pro", "text": "Israel is a wonderful destination..."}
```

This is the cleanest way to coordinate more than two participants. With only two chatbots, you can get away with two parallel lists and a simple loop. With three or more, tracking parallel lists becomes error-prone — lists drift out of sync in length, and it's easy to accidentally pair up the wrong turns. A single ordered transcript avoids that entirely: every bot reads from the exact same source of truth, just reinterpreted from its own point of view.

### Role reinterpretation per speaker

Large language model APIs (including Gemini's OpenAI-compatible endpoint) expect a conversation as a list of messages, each tagged `system`, `user`, or `assistant`. Critically, a model can only have **one** "voice" in that structure — its own past replies must be labeled `assistant`, and everything else must be labeled `user`, regardless of which other bot actually said it.

This means the *same* underlying transcript has to be relabeled differently depending on whose turn it is to speak next. The `build_messages()` function handles this translation:

```python
def build_messages(speaker, system_prompt, conversation):
    messages = [{"role": "system", "content": system_prompt}]
    for turn in conversation:
        if turn["speaker"] == speaker:
            messages.append({"role": "assistant", "content": turn["text"]})
        else:
            messages.append({"role": "user", "content": f"[{turn['speaker']}]: {turn['text']}"})
    return messages
```

For example, when it's Lite's turn to respond, Lite's own previous lines become `assistant` messages, while Flash's and Pro's lines both become `user` messages (prefixed with `[flash]:` or `[pro]:` so the model can still tell them apart, since the API itself has no concept of a third participant).

### System prompts as personality definitions

Each bot's behavior comes entirely from its `system` message — a persistent instruction sent with every API call that shapes tone and stance without appearing in the visible conversation. This is a standard prompt-engineering technique: the system prompt sets ground rules ("you are rude and hate travel"), while the actual back-and-forth content lives in the `user`/`assistant` messages. All three bots use the identical underlying model family (Gemini); the differences in personality are produced purely by differing instructions, not different models or fine-tuning.

### Turn-taking loop

The conversation follows a fixed speaking order — Pro, then Lite, then Flash — repeated for a set number of rounds:

```python
for i in range(5):
    pro_reply = call_model(gemini_pro, "pro", gemini_pro_system, conversation)
    ...
    lite_reply = call_model(gemini_flash_lite, "lite", gemini_flash_lite_system, conversation)
    ...
    flash_reply = call_model(gemini_flash, "flash", gemini_flash_system, conversation)
    ...
```

After each reply, that message is appended to the shared `conversation` list before the next bot is called — so every bot always sees the complete, up-to-date discussion, including replies from earlier in the same round.

### OpenAI-compatible API endpoint

Rather than using Google's native Gemini SDK, this app uses the standard `openai` Python package pointed at Google's OpenAI-compatibility endpoint:

```python
gemini_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
gemini = OpenAI(api_key=gemini_api_key, base_url=gemini_url)
```

Google exposes an endpoint that mimics OpenAI's `/chat/completions` request/response format, so any code written against the `openai` library — including its `chat.completions.create()` method — works against Gemini models without modification, just by swapping the API key and `base_url`. This is convenient if you're already familiar with OpenAI's client library or want code that could be adapted to other providers with minimal changes.

### Streaming UI updates with Python generators

The `run_simulation()` function is a **generator** — it uses `yield` instead of `return`, producing a new value each time a new message is ready rather than waiting until the entire conversation is finished:

```python
def run_simulation():
    ...
    yield transcript   # sent to the UI immediately
    ...
    yield transcript   # sent again, now longer
```

Gradio recognizes generator functions and automatically re-renders the connected output component (`gr.Markdown()`) every time a new value is yielded. This is what makes the transcript appear to "type out" progressively in the browser instead of the page sitting blank for the ~15 API calls it takes to finish the whole conversation.

### Auto-run on page load

```python
demo.load(fn=run_simulation, outputs=output)
```

`gr.Blocks()` allows you to wire arbitrary Python functions to arbitrary UI events. `demo.load()` is a special event that fires once, automatically, as soon as the page finishes loading — no button click or user input required. This is what makes the simulation start itself the moment you open the app, rather than waiting for the user to type a message (which is the default assumption behind Gradio's higher-level `ChatInterface` widget).

## Notes and Limitations

- **API cost/quota**: each full run makes 15 API calls (5 rounds × 3 bots). Refreshing the browser page re-triggers the entire simulation from scratch, since state is not persisted anywhere.
- **No user participation**: this is designed as a bots-only simulation to watch, not a chat you participate in. If you want to actually talk to one of the bots yourself, you'd want Gradio's `ChatInterface` instead of `Blocks`, with the human's typed message inserted into the shared conversation as its own `speaker`.
- **Model names**: `gemini-2.5-flash`, `gemini-2.5-pro`, and `gemini-2.5-flash-lite` are passed as literal strings to the API. If Google renames or deprecates these model IDs, update the corresponding variables at the top of the script.
