from openai import OpenAI
from memory import ChatMemory

class ChatAI:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.client = OpenAI()
        self.memory = ChatMemory()

    def generate_response(self, prompt: str, chat_id: str) -> str:
        conversation_history = self.memory.get_memory(chat_id)
        # Append the new user message to the conversation history
        conversation_history.append({"role": "user", "content": prompt})
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=conversation_history
        )

        assistant_reply = response.choices[0].message.content
        conversation_history.append({"role": "assistant", "content": assistant_reply})
        self.memory.store_message(chat_id, conversation_history)

        return assistant_reply
