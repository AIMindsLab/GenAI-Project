from openai import OpenAI
import json

from chatllm import tools
from chatllm.chat_ai import ChatAI

client = OpenAI()

SYSTEM_PROMPT = """
You are an intelligent AI orchestrator.

Your responsibility is to understand user intent
and select appropriate tools.

Rules:
1. Simple questions: respond directly.
2. Audio transcription: call transcribe_audio.
3. Audio translation: call transcribe_audio first,
   then translate_text.
4. Audio to image: call transcribe_audio first,
   then generate_image.
5. Text to image: call generate_image.
6. Never call image generation unless requested.
7. Use the results of tools to formulate your response.
"""
class Orchestrator:
    def __init__(self):
        self.client = OpenAI()
        self.available_tools = tools.available_tools()
        self.chat_ai = ChatAI()
        self.tool_dispatch = {
            "generate_image": self.chat_ai.generate_image,
            "transcribe_audio": self.chat_ai.transcribe_audio
        }

    def orchestrate(self, user_prompt):

        available_tools = self.available_tools

        response = self.client.responses.create(
            model="gpt-4.1-mini",
            instructions=SYSTEM_PROMPT,
            input=user_prompt,
            tools=available_tools,
            parallel_tool_calls=False
        )

        function_calls = response.output[0]

            # No more function calls: return final answer
        if not function_calls:
            return {"text_response": response.output_text}

                # Convert JSON arguments into dictionary
        args = json.loads(function_calls.arguments)

        tool = self.tool_dispatch.get(function_calls.name)
        if tool is None:
            raise RuntimeError(f"Unknown tool requested: {function_calls.name}")

        result = tool(**args)
        return result

